"""Stripe test-mode funding: start a Checkout session and apply its result once."""
import uuid

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from contracts.models import Milestone

from . import stripe_gateway
from .models import DemoPayment, StripeCheckout
from .services import check_can_fund, record_funding

UPI_MAX_AMOUNT = 100000
CURRENCY = 'INR'


def _minor_units(amount):
    return int(amount * 100)


def start_checkout(*, milestone_id, actor, method, success_url, cancel_url):
    """Return the Stripe-hosted page URL, or None if an earlier payment just completed."""
    if method not in StripeCheckout.Method.values:
        raise ValidationError('Choose card or UPI.')
    milestone = Milestone.objects.select_related('contract').get(pk=milestone_id)
    contract = milestone.contract
    check_can_fund(milestone, contract, actor)
    if contract.currency != CURRENCY:
        raise ValidationError('Online payment is available for INR contracts only.')
    if method == StripeCheckout.Method.UPI and milestone.amount > UPI_MAX_AMOUNT:
        raise ValidationError('UPI allows at most INR 1,00,000 per payment. Use card for this milestone.')

    # Close any earlier open page for this milestone so it cannot be paid twice.
    for previous in milestone.stripe_checkouts.filter(status=StripeCheckout.Status.OPEN):
        try:
            stripe_gateway.expire_checkout_session(previous.session_id)
        except stripe_gateway.StripeError:
            if apply_session(stripe_gateway.retrieve_checkout_session(previous.session_id)) == StripeCheckout.Status.PAID:
                return None
        StripeCheckout.objects.filter(pk=previous.pk, status=StripeCheckout.Status.OPEN).update(status=StripeCheckout.Status.EXPIRED)

    reference = uuid.uuid4()
    session = stripe_gateway.create_checkout_session({
        'mode': 'payment',
        'payment_method_types[0]': method,
        'line_items[0][quantity]': 1,
        'line_items[0][price_data][currency]': CURRENCY.lower(),
        'line_items[0][price_data][unit_amount]': _minor_units(milestone.amount),
        'line_items[0][price_data][product_data][name]': f'{contract.title}: {milestone.title}'[:250],
        'client_reference_id': reference.hex,
        'metadata[checkout_ref]': reference.hex,
        'metadata[milestone_id]': milestone.pk,
        'success_url': success_url + '?session_id={CHECKOUT_SESSION_ID}',
        'cancel_url': cancel_url,
    }, idempotency_key=reference.hex)
    StripeCheckout.objects.create(
        reference=reference, milestone=milestone, client=actor, method=method,
        session_id=session['id'], amount=milestone.amount, currency=contract.currency,
    )
    return session['url']


@transaction.atomic
def apply_session(session):
    """Apply a session fetched from Stripe or sent by a signed webhook. Safe to call twice."""
    checkout = StripeCheckout.objects.select_for_update().select_related('client').filter(session_id=session.get('id', '')).first()
    if checkout is None:
        return None
    if checkout.status in (StripeCheckout.Status.PAID, StripeCheckout.Status.NOT_APPLIED):
        return checkout.status
    if session.get('status') == 'expired':
        checkout.status = StripeCheckout.Status.EXPIRED
        checkout.save(update_fields=('status',))
        return checkout.status
    if session.get('payment_status') != 'paid':
        return checkout.status
    if (
        session.get('livemode') is not False
        or session.get('amount_total') != _minor_units(checkout.amount)
        or str(session.get('currency', '')).upper() != checkout.currency
        or (session.get('metadata') or {}).get('checkout_ref') != checkout.reference.hex
    ):
        raise ValidationError('The Stripe result does not match this payment request.')

    milestone = Milestone.objects.select_for_update().select_related('contract').get(pk=checkout.milestone_id)
    try:
        check_can_fund(milestone, milestone.contract, checkout.client)
    except ValidationError:
        checkout.status = StripeCheckout.Status.NOT_APPLIED
    else:
        record_funding(
            milestone=milestone, actor=checkout.client,
            provider=DemoPayment.Provider.STRIPE_TEST, method=checkout.method,
        )
        checkout.status = StripeCheckout.Status.PAID
    checkout.completed_at = timezone.now()
    checkout.save(update_fields=('status', 'completed_at'))
    return checkout.status
