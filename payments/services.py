from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from auditlog.services import record_event
from notifications.services import notify_contract_counterparty
from invoices.services import issue_demo_invoice
from fraud.services import evaluate_demo_payment
from contracts.models import Contract, Milestone

from .models import DemoPayment


def check_can_fund(milestone, contract, actor):
    if actor.pk != contract.client_id or actor.role != actor.Role.CLIENT:
        raise PermissionDenied('Only the client on this contract can pay for a milestone.')
    if contract.status not in (Contract.Status.ACCEPTED, Contract.Status.IN_PROGRESS):
        raise ValidationError('The contract must be accepted before payment.')
    if milestone.status != Milestone.Status.AWAITING_FUNDING:
        raise ValidationError('This milestone is not awaiting payment.')
    earlier = contract.milestones.filter(sequence__lt=milestone.sequence).exclude(status=Milestone.Status.RELEASED).first()
    if earlier:
        raise ValidationError(f'Approve milestone {earlier.sequence} ({earlier.title}) before paying for this one.')


@transaction.atomic
def simulate_funding(*, milestone_id, actor):
    milestone = Milestone.objects.select_for_update().select_related('contract').get(pk=milestone_id)
    check_can_fund(milestone, milestone.contract, actor)
    return record_funding(milestone=milestone, actor=actor)


def record_funding(*, milestone, actor, provider=DemoPayment.Provider.SIMULATED, method=''):
    """Mark a locked, validated milestone as funded. Call inside a transaction."""
    contract = milestone.contract
    payment = DemoPayment.objects.create(
        milestone=milestone,
        initiated_by=actor,
        amount=milestone.amount,
        currency=contract.currency,
        status=DemoPayment.Status.FUNDED,
        provider=provider,
        method=method,
    )
    evaluate_demo_payment(payment)
    milestone.status = Milestone.Status.FUNDED
    milestone.save(update_fields=('status',))
    if contract.status == Contract.Status.ACCEPTED:
        contract.status = Contract.Status.IN_PROGRESS
        contract.save(update_fields=('status', 'updated_at'))
    payload = {
        'milestone_id': milestone.pk,
        'amount': str(payment.amount),
        'currency': payment.currency,
        'demo_reference': payment.reference.hex,
    }
    if provider == DemoPayment.Provider.STRIPE_TEST:
        payload.update(provider=provider, payment_method=method)
    record_event(contract=contract, actor=actor, event_type='demo_funding_recorded', payload=payload)
    notify_contract_counterparty(contract=contract, actor=actor, kind='demo_funding', title='Milestone paid', message=f'{actor.display_name} paid for “{milestone.title}”. You can start work.')
    return payment


@transaction.atomic
def simulate_release(*, milestone_id, actor):
    milestone = Milestone.objects.select_for_update().select_related('contract').get(pk=milestone_id)
    contract = milestone.contract
    if actor.pk != contract.client_id or actor.role != actor.Role.CLIENT:
        raise PermissionDenied('Only the client on this contract can approve and release this payment.')
    if milestone.status != Milestone.Status.SUBMITTED:
        raise ValidationError('A submitted milestone is required before release.')
    payment = milestone.payments.select_for_update().filter(status=DemoPayment.Status.FUNDED).first()
    if not payment:
        raise ValidationError('There is no payment to release.')
    payment.status = DemoPayment.Status.RELEASED
    payment.released_at = timezone.now()
    payment.save(update_fields=('status', 'released_at'))
    milestone.status = Milestone.Status.RELEASED
    milestone.save(update_fields=('status',))
    if not contract.milestones.exclude(status=Milestone.Status.RELEASED).exists():
        contract.status = Contract.Status.COMPLETED
        contract.save(update_fields=('status', 'updated_at'))
    invoice = issue_demo_invoice(payment)
    record_event(contract=contract, actor=actor, event_type='demo_payment_released', payload={
        'milestone_id': milestone.pk,
        'amount': str(payment.amount),
        'currency': payment.currency,
        'demo_reference': payment.reference.hex,
        'contract_completed': contract.status == Contract.Status.COMPLETED,
    })
    record_event(contract=contract, actor=actor, event_type='demo_invoice_issued', payload={'invoice_number': invoice.number, 'milestone_id': milestone.pk, 'amount': str(invoice.amount), 'currency': invoice.currency})
    notify_contract_counterparty(contract=contract, actor=actor, kind='demo_payment_released', title='Milestone approved', message=f'{actor.display_name} approved “{milestone.title}” and released the payment.')
    return payment
