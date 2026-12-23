from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponse, HttpResponseBadRequest
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from contracts.models import Contract, Milestone

from . import stripe_gateway
from .checkout import apply_session, start_checkout
from .models import StripeCheckout
from .services import simulate_release


@login_required
@require_POST
def release_milestone(request, milestone_id):
    milestone = get_object_or_404(Milestone.objects.select_related('contract'), pk=milestone_id)
    try:
        simulate_release(milestone_id=milestone.pk, actor=request.user)
        messages.success(request, 'Work approved and payment released.')
    except PermissionDenied:
        raise
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect('contracts:contract_detail', pk=milestone.contract_id)


@login_required
@require_POST
def stripe_checkout(request, milestone_id, method):
    milestone = get_object_or_404(Milestone.objects.select_related('contract'), pk=milestone_id)
    back = reverse('contracts:contract_detail', kwargs={'pk': milestone.contract_id})
    try:
        url = start_checkout(
            milestone_id=milestone.pk, actor=request.user, method=method,
            success_url=request.build_absolute_uri(reverse('payments:stripe_return')),
            cancel_url=request.build_absolute_uri(back),
        )
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect(back)
    except stripe_gateway.StripeError as error:
        messages.error(request, f'Stripe could not start the payment: {error}')
        return redirect(back)
    if url is None:
        messages.success(request, 'Your earlier payment had already completed. The milestone is paid.')
        return redirect(back)
    return redirect(url)


@login_required
@require_GET
def stripe_return(request):
    """Stripe sends the browser here. The result is confirmed with Stripe, not trusted from the URL."""
    checkout = get_object_or_404(
        StripeCheckout.objects.select_related('milestone'),
        session_id=request.GET.get('session_id', ''), client=request.user,
    )
    try:
        status = apply_session(stripe_gateway.retrieve_checkout_session(checkout.session_id))
    except (ValidationError, stripe_gateway.StripeError) as error:
        messages.error(request, f'The payment could not be confirmed yet: {getattr(error, "messages", [error])[0]}')
    else:
        if status == StripeCheckout.Status.PAID:
            messages.success(request, f'Payment received by {checkout.get_method_display()}. The freelancer can start work.')
        elif status == StripeCheckout.Status.NOT_APPLIED:
            messages.error(request, 'This payment went through but the milestone was no longer awaiting payment, so it was not applied. Contact support.')
        else:
            messages.error(request, 'The payment is not complete yet. Reload this page in a few seconds.')
    return redirect('contracts:contract_detail', pk=checkout.milestone.contract_id)


@csrf_exempt
@require_POST
def stripe_webhook(request):
    try:
        event = stripe_gateway.parse_webhook(request.body, request.headers.get('Stripe-Signature', ''))
    except stripe_gateway.StripeError:
        return HttpResponseBadRequest('invalid webhook')
    if event.get('type') in ('checkout.session.completed', 'checkout.session.async_payment_succeeded', 'checkout.session.expired'):
        try:
            apply_session(event['data']['object'])
        except (ValidationError, KeyError, TypeError):
            return HttpResponseBadRequest('event does not match')
    return HttpResponse('ok')
