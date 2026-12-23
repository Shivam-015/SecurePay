"""Small Stripe client for TEST MODE only (stdlib, no SDK).

Card and UPI details are entered on Stripe's hosted Checkout page, so they never
reach this application. Live keys are refused on purpose: this is a college demo.
"""
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

API_BASE = 'https://api.stripe.com/v1/'
TEST_KEY_PREFIXES = ('sk_test_', 'rk_test_')
SIGNATURE_TOLERANCE_SECONDS = 300


class StripeError(Exception):
    pass


def is_enabled():
    return settings.STRIPE_SECRET_KEY.startswith(TEST_KEY_PREFIXES)


def _request(method, path, params=None, idempotency_key=None):
    if not is_enabled():
        raise StripeError('Stripe test mode is not configured.')
    headers = {'Authorization': f'Bearer {settings.STRIPE_SECRET_KEY}'}
    data = None
    if method == 'POST':
        data = urllib.parse.urlencode(params or {}).encode()
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
    if idempotency_key:
        headers['Idempotency-Key'] = idempotency_key
    request = urllib.request.Request(API_BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            message = json.load(error)['error']['message']
        except (ValueError, KeyError, TypeError):
            message = f'Stripe returned HTTP {error.code}.'
        raise StripeError(message) from error
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise StripeError('Could not reach Stripe. Check your internet connection and try again.') from error


def create_checkout_session(params, *, idempotency_key):
    return _request('POST', 'checkout/sessions', params, idempotency_key)


def retrieve_checkout_session(session_id):
    return _request('GET', 'checkout/sessions/' + urllib.parse.quote(session_id, safe=''))


def expire_checkout_session(session_id):
    return _request('POST', f'checkout/sessions/{urllib.parse.quote(session_id, safe="")}/expire')


def parse_webhook(payload, signature_header):
    """Return the event dict if the Stripe-Signature header is valid, else raise."""
    secret = settings.STRIPE_WEBHOOK_SECRET
    if not secret:
        raise StripeError('Webhook secret is not configured.')
    timestamp, signatures = None, []
    for item in signature_header.split(','):
        key, _, value = item.strip().partition('=')
        if key == 't':
            timestamp = value
        elif key == 'v1':
            signatures.append(value)
    if not timestamp or not timestamp.isdigit() or not signatures:
        raise StripeError('Malformed signature header.')
    if abs(time.time() - int(timestamp)) > SIGNATURE_TOLERANCE_SECONDS:
        raise StripeError('Signature timestamp is outside the allowed window.')
    expected = hmac.new(secret.encode(), timestamp.encode() + b'.' + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected.encode(), signature.encode()) for signature in signatures):
        raise StripeError('Signature does not match.')
    try:
        return json.loads(payload)
    except ValueError as error:
        raise StripeError('Webhook body is not valid JSON.') from error
