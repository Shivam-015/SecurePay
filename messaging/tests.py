import shutil
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from contracts.models import Contract
from notifications.models import Notification

from .models import Message

MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA)
class AttachmentTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.a = User.objects.create_user('a@example.com', 'pw-for-tests-1', display_name='A', role='client', is_active=True)
        self.b = User.objects.create_user('b@example.com', 'pw-for-tests-1', display_name='B', role='freelancer', is_active=True)
        self.other = User.objects.create_user('o@example.com', 'pw-for-tests-1', display_name='O', is_active=True)
        self.contract = Contract.objects.create(client=self.a, freelancer=self.b, title='T', scope='S', total_amount=Decimal('10'))
        self.url = reverse('messaging:conversation', args=[self.contract.pk])
        self.client.force_login(self.a)

    def test_file_can_be_sent_and_only_participants_can_open_it(self):
        self.client.post(self.url, {'body': '', 'attachment': SimpleUploadedFile('brief.pdf', b'%PDF-1.4 test')})
        message = Message.objects.get()
        self.assertEqual(message.attachment_name, 'brief.pdf')
        link = reverse('messaging:attachment', args=[message.pk])
        self.client.force_login(self.b)
        self.assertContains(self.client.get(self.url), 'brief.pdf')
        response = self.client.get(link)
        self.assertIn('attachment', response['Content-Disposition'])
        # Read the body instead of calling close(): a direct close() drops the PostgreSQL test connection.
        self.assertEqual(b''.join(response.streaming_content), b'%PDF-1.4 test')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(link).status_code, 404)

    def test_empty_messages_and_unsafe_types_are_refused(self):
        self.client.post(self.url, {'body': '  '})
        self.client.post(self.url, {'body': 'x', 'attachment': SimpleUploadedFile('page.svg', b'<svg/>')})
        self.assertFalse(Message.objects.exists())

    def test_popup_feed_lists_only_new_unread_items_of_the_signed_in_user(self):
        self.client.post(self.url, {'body': 'Hello'})
        self.client.force_login(self.b)
        first = self.client.get(reverse('notifications:feed')).json()
        self.assertEqual(len(first['items']), 1)
        again = self.client.get(reverse('notifications:feed'), {'after': first['latest']}).json()
        self.assertEqual(again['items'], [])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('notifications:feed')).json()['items'], [])
        self.assertEqual(Notification.objects.count(), 1)
