import hashlib
import hmac
import json
import time
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from contracts.models import Contract, Milestone

from .models import DemoPayment, StripeCheckout

User = get_user_model()
GATEWAY = 'payments.stripe_gateway.'


@override_settings(STRIPE_SECRET_KEY='sk_test_dummy', STRIPE_WEBHOOK_SECRET='whsec_dummy')
class StripeCheckoutTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user('c@example.com', 'pw-for-tests-1', display_name='Client', role='client', is_active=True)
        self.freelancer = User.objects.create_user('f@example.com', 'pw-for-tests-1', display_name='Free', role='freelancer', is_active=True)
        self.contract = Contract.objects.create(
            client=self.client_user, freelancer=self.freelancer, title='Site', scope='Build', currency='INR',
            total_amount=Decimal('500.00'), status=Contract.Status.ACCEPTED,
        )
        self.milestone = Milestone.objects.create(
            contract=self.contract, sequence=1, title='Draft', amount=Decimal('500.00'),
            due_date=date.today() + timedelta(days=7),
        )
        self.client.force_login(self.client_user)

    def start(self, method='card'):
        url = reverse('payments:stripe_checkout', args=[self.milestone.pk, method])
        with mock.patch(GATEWAY + 'create_checkout_session', return_value={'id': 'cs_test_1', 'url': 'https://checkout.stripe.com/c/pay/cs_test_1'}) as create:
            response = self.client.post(url)
        return response, create

    def session(self, **overrides):
        checkout = StripeCheckout.objects.get()
        data = {
            'id': checkout.session_id, 'status': 'complete', 'payment_status': 'paid', 'livemode': False,
            'amount_total': 50000, 'currency': 'inr', 'metadata': {'checkout_ref': checkout.reference.hex},
        }
        data.update(overrides)
        return data

    def come_back(self, session):
        with mock.patch(GATEWAY + 'retrieve_checkout_session', return_value=session):
            return self.client.get(reverse('payments:stripe_return'), {'session_id': 'cs_test_1'})

    def send_webhook(self, session, secret='whsec_dummy'):
        body = json.dumps({'type': 'checkout.session.completed', 'data': {'object': session}}).encode()
        stamp = str(int(time.time()))
        signature = hmac.new(secret.encode(), stamp.encode() + b'.' + body, hashlib.sha256).hexdigest()
        return self.client.post(reverse('payments:stripe_webhook'), body, content_type='application/json', HTTP_STRIPE_SIGNATURE=f't={stamp},v1={signature}')

    def assert_funded(self, count):
        self.milestone.refresh_from_db()
        self.assertEqual(DemoPayment.objects.count(), count)
        self.assertEqual(self.milestone.status, Milestone.Status.FUNDED if count else Milestone.Status.AWAITING_FUNDING)

    def test_card_and_upi_send_the_chosen_method_and_amount(self):
        for method in ('card', 'upi'):
            StripeCheckout.objects.all().delete()
            response, create = self.start(method)
            self.assertEqual(response['Location'], 'https://checkout.stripe.com/c/pay/cs_test_1')
            params = create.call_args.args[0]
            self.assertEqual(params['payment_method_types[0]'], method)
            self.assertEqual(params['line_items[0][price_data][unit_amount]'], 50000)
        self.assert_funded(0)

    def test_paid_return_funds_once_even_with_webhook(self):
        self.start('upi')
        session = self.session()
        self.come_back(session)
        self.assertEqual(self.send_webhook(session).status_code, 200)
        self.come_back(session)
        self.assert_funded(1)
        payment = DemoPayment.objects.get()
        self.assertEqual((payment.provider, payment.method), ('stripe_test', 'upi'))
        self.contract.refresh_from_db()
        self.assertEqual(self.contract.status, Contract.Status.IN_PROGRESS)

    def test_unpaid_mismatched_or_live_results_do_not_fund(self):
        self.start()
        for bad in ({'payment_status': 'unpaid'}, {'amount_total': 100}, {'livemode': True}, {'metadata': {}}):
            self.come_back(self.session(**bad))
            self.assert_funded(0)

    def test_webhook_with_wrong_signature_is_rejected(self):
        self.start()
        self.assertEqual(self.send_webhook(self.session(), secret='whsec_other').status_code, 400)
        self.assert_funded(0)

    def test_only_the_contract_client_can_start_or_confirm(self):
        self.client.force_login(self.freelancer)
        response, create = self.start()
        self.assertEqual(response.status_code, 403)
        create.assert_not_called()
        self.client.force_login(self.client_user)
        self.start()
        self.client.force_login(self.freelancer)
        self.assertEqual(self.come_back(self.session()).status_code, 404)
        self.assert_funded(0)

    @override_settings(STRIPE_SECRET_KEY='sk_live_dummy')
    def test_live_keys_are_refused(self):
        url = reverse('payments:stripe_checkout', args=[self.milestone.pk, 'card'])
        with mock.patch('urllib.request.urlopen') as urlopen:
            self.client.post(url)
        urlopen.assert_not_called()
        self.assertFalse(StripeCheckout.objects.exists())

    def test_next_milestone_is_locked_until_earlier_one_is_approved(self):
        second = Milestone.objects.create(
            contract=self.contract, sequence=2, title='Final', amount=Decimal('100.00'),
            due_date=date.today() + timedelta(days=9),
        )
        url = reverse('payments:stripe_checkout', args=[second.pk, 'card'])
        with mock.patch(GATEWAY + 'create_checkout_session') as create:
            self.client.post(url)
        create.assert_not_called()
        self.assertFalse(StripeCheckout.objects.exists())
        Milestone.objects.filter(pk=self.milestone.pk).update(status=Milestone.Status.RELEASED)
        with mock.patch(GATEWAY + 'create_checkout_session', return_value={'id': 'cs_test_2', 'url': 'https://checkout.stripe.com/x'}) as create:
            self.client.post(url)
        create.assert_called_once()
