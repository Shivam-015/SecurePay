import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class DemoPayment(models.Model):
    """A local simulation record. It does not represent or move real money."""

    class Status(models.TextChoices):
        FUNDED = 'funded', 'Paid'
        RELEASED = 'released', 'Released'

    class Provider(models.TextChoices):
        SIMULATED = 'simulated', 'Manual record'
        STRIPE_TEST = 'stripe_test', 'Stripe'

    milestone = models.ForeignKey('contracts.Milestone', on_delete=models.PROTECT, related_name='payments')
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='demo_payments')
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    amount = models.DecimalField(max_digits=11, decimal_places=2, validators=[MinValueValidator(0.01)])
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.FUNDED)
    provider = models.CharField(max_length=12, choices=Provider.choices, default=Provider.SIMULATED)
    method = models.CharField(max_length=8, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    released_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'PAY-{self.reference} ({self.get_status_display()})'


class StripeCheckout(models.Model):
    """One Stripe test-mode Checkout page opened for a milestone."""

    class Method(models.TextChoices):
        CARD = 'card', 'Card'
        UPI = 'upi', 'UPI'

    class Status(models.TextChoices):
        OPEN = 'open', 'Waiting for payment'
        PAID = 'paid', 'Paid'
        EXPIRED = 'expired', 'Expired'
        NOT_APPLIED = 'not_applied', 'Paid but not applied'

    reference = models.UUIDField(unique=True, editable=False)
    milestone = models.ForeignKey('contracts.Milestone', on_delete=models.PROTECT, related_name='stripe_checkouts')
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='stripe_checkouts')
    method = models.CharField(max_length=8, choices=Method.choices)
    session_id = models.CharField(max_length=255, unique=True)
    amount = models.DecimalField(max_digits=11, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.get_method_display()} checkout for milestone {self.milestone_id} ({self.get_status_display()})'
