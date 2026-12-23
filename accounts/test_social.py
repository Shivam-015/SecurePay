import time
import urllib.parse
from unittest import mock

import jwt
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import SocialAccount, User

EXCHANGE = 'accounts.social._exchange_code'


@override_settings(GOOGLE_CLIENT_ID='gid', GOOGLE_CLIENT_SECRET='gsecret')
class SocialSignInTests(TestCase):
    def sign_in(self, **claims):
        start = self.client.post(reverse('accounts:social_start', args=['google']))
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(start['Location']).query)
        data = {
            'iss': 'https://accounts.google.com', 'aud': 'gid', 'exp': int(time.time()) + 300, 'sub': '42',
            'email': 'new@example.com', 'email_verified': True, 'name': 'New Person', 'nonce': query['nonce'][0],
        }
        data.update(claims)
        token = jwt.encode(data, 'x' * 40, algorithm='HS256')
        with mock.patch(EXCHANGE, return_value={'id_token': token}):
            return self.client.get(reverse('accounts:social_callback', args=['google']), {'code': 'c', 'state': query['state'][0]})

    def test_new_person_picks_a_role_then_is_signed_in(self):
        self.assertRedirects(self.sign_in(), reverse('accounts:social_signup'))
        self.client.post(reverse('accounts:social_signup'), {'display_name': 'New Person', 'role': 'freelancer'})
        user = User.objects.get(email='new@example.com')
        self.assertFalse(user.has_usable_password())
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
        self.client.logout()
        self.assertRedirects(self.sign_in(), reverse('accounts:dashboard'), fetch_redirect_response=False)

    def test_existing_account_needs_its_password_before_linking(self):
        User.objects.create_user('new@example.com', 'a-long-password-1', display_name='Old', is_active=True)
        self.assertRedirects(self.sign_in(), reverse('accounts:social_link'))
        self.client.post(reverse('accounts:social_link'), {'password': 'wrong'})
        self.assertFalse(SocialAccount.objects.exists())
        self.client.post(reverse('accounts:social_link'), {'password': 'a-long-password-1'})
        self.assertTrue(SocialAccount.objects.exists())

    def test_bad_replies_are_refused(self):
        for claims in ({'aud': 'other'}, {'nonce': 'x'}, {'email_verified': False}, {'exp': 1}):
            self.assertRedirects(self.sign_in(**claims), reverse('accounts:login'))
        response = self.client.get(reverse('accounts:social_callback', args=['google']), {'code': 'c', 'state': 'forged'})
        self.assertRedirects(response, reverse('accounts:login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_unconfigured_provider_shows_a_message(self):
        response = self.client.post(reverse('accounts:social_start', args=['apple']), follow=True)
        self.assertContains(response, 'Apple sign-in is not set up yet')
