"""Google and Apple sign-in (OpenID Connect authorization code flow).

The ID token is read straight from the provider's token endpoint over TLS with our
client secret, so issuer, audience, expiry and nonce are checked (OIDC Core 3.1.3.7).
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt
from django.conf import settings

PROVIDERS = {
    'google': {
        'label': 'Google',
        'authorize': 'https://accounts.google.com/o/oauth2/v2/auth',
        'token': 'https://oauth2.googleapis.com/token',
        'issuers': ('https://accounts.google.com', 'accounts.google.com'),
        'extra': {'scope': 'openid email profile', 'prompt': 'select_account'},
    },
    'apple': {
        'label': 'Apple',
        'authorize': 'https://appleid.apple.com/auth/authorize',
        'token': 'https://appleid.apple.com/auth/token',
        'issuers': ('https://appleid.apple.com',),
        'extra': {'scope': 'name email', 'response_mode': 'form_post'},
    },
}


class SocialAuthError(Exception):
    pass


def client_id(provider):
    return settings.GOOGLE_CLIENT_ID if provider == 'google' else settings.APPLE_CLIENT_ID


def is_configured(provider):
    if provider == 'google':
        return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)
    return bool(settings.APPLE_CLIENT_ID and settings.APPLE_TEAM_ID and settings.APPLE_KEY_ID and settings.APPLE_PRIVATE_KEY)


def _client_secret(provider):
    if provider == 'google':
        return settings.GOOGLE_CLIENT_SECRET
    now = int(time.time())
    return jwt.encode(
        {'iss': settings.APPLE_TEAM_ID, 'iat': now, 'exp': now + 300, 'aud': 'https://appleid.apple.com', 'sub': settings.APPLE_CLIENT_ID},
        settings.APPLE_PRIVATE_KEY, algorithm='ES256', headers={'kid': settings.APPLE_KEY_ID},
    )


def authorize_url(provider, *, redirect_uri, state, nonce):
    params = {
        'client_id': client_id(provider), 'redirect_uri': redirect_uri, 'response_type': 'code',
        'state': state, 'nonce': nonce, **PROVIDERS[provider]['extra'],
    }
    return PROVIDERS[provider]['authorize'] + '?' + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def _exchange_code(provider, code, redirect_uri):
    data = urllib.parse.urlencode({
        'grant_type': 'authorization_code', 'code': code, 'redirect_uri': redirect_uri,
        'client_id': client_id(provider), 'client_secret': _client_secret(provider),
    }).encode()
    request = urllib.request.Request(PROVIDERS[provider]['token'], data=data, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise SocialAuthError('The provider did not accept the sign-in.') from error


def fetch_identity(provider, *, code, redirect_uri, nonce):
    """Return {'subject', 'email', 'name'} for a verified sign-in, else raise."""
    try:
        token = _exchange_code(provider, code, redirect_uri)['id_token']
        claims = jwt.decode(token, options={'verify_signature': False})
    except (KeyError, jwt.PyJWTError) as error:
        raise SocialAuthError('The provider reply could not be read.') from error
    audience = claims.get('aud')
    if isinstance(audience, str):
        audience = [audience]
    if (
        claims.get('iss') not in PROVIDERS[provider]['issuers']
        or client_id(provider) not in (audience or [])
        or claims.get('exp', 0) < time.time()
        or claims.get('nonce') != nonce
        or not claims.get('sub')
    ):
        raise SocialAuthError('The sign-in reply failed a security check.')
    email = str(claims.get('email', '')).strip().lower()
    if not email or str(claims.get('email_verified', '')).lower() != 'true':
        raise SocialAuthError('That account has no verified email address.')
    return {'subject': str(claims['sub']), 'email': email, 'name': str(claims.get('name', ''))[:80]}
