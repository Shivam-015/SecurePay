import json
import secrets
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from . import social
from .forms import SocialLinkForm, SocialSignupForm
from .models import SocialAccount, User

BACKEND = 'django.contrib.auth.backends.ModelBackend'


def _provider(name):
    if name not in social.PROVIDERS:
        raise Http404
    return social.PROVIDERS[name]


def _redirect_uri(request, provider):
    return request.build_absolute_uri(reverse('accounts:social_callback', args=[provider]))


@require_POST
def social_start(request, provider):
    label = _provider(provider)['label']
    if not social.is_configured(provider):
        messages.error(request, f'{label} sign-in is not set up yet. Use your email and password.')
        return redirect('accounts:login')
    flow = {'provider': provider, 'state': secrets.token_urlsafe(24), 'nonce': secrets.token_urlsafe(24)}
    request.session['oauth_flow'] = flow
    return redirect(social.authorize_url(provider, redirect_uri=_redirect_uri(request, provider), state=flow['state'], nonce=flow['nonce']))


def _fail(request, text):
    messages.error(request, text)
    return redirect('accounts:login')


@csrf_exempt  # Apple posts here from its own site; the one-time state value guards the request.
@require_http_methods(['GET', 'POST'])
def social_callback(request, provider):
    _provider(provider)
    if request.method == 'POST':
        # A cross-site POST carries no session cookie, so continue as a top-level GET.
        params = {key: request.POST[key] for key in ('code', 'state', 'error') if key in request.POST}
        try:
            name = json.loads(request.POST.get('user', '')).get('name', {})
            params['name'] = f"{name.get('firstName', '')} {name.get('lastName', '')}".strip()[:80]
        except (ValueError, AttributeError):
            pass
        response = redirect(reverse('accounts:social_callback', args=[provider]) + '?' + urlencode(params))
        response.status_code = 303
        return response

    flow = request.session.pop('oauth_flow', None)
    code = request.GET.get('code')
    if not flow or flow['provider'] != provider or not secrets.compare_digest(flow['state'], request.GET.get('state', '')):
        return _fail(request, 'That sign-in attempt expired. Please try again.')
    if not code:
        return _fail(request, 'Sign-in was cancelled.')
    try:
        identity = social.fetch_identity(provider, code=code, redirect_uri=_redirect_uri(request, provider), nonce=flow['nonce'])
    except social.SocialAuthError as error:
        return _fail(request, str(error))

    linked = SocialAccount.objects.filter(provider=provider, subject=identity['subject']).select_related('user').first()
    if linked:
        if not linked.user.is_active:
            return _fail(request, 'This account is not active.')
        login(request, linked.user, backend=BACKEND)
        return redirect('accounts:dashboard')
    identity['provider'] = provider
    identity['name'] = identity['name'] or request.GET.get('name', '')[:80]
    request.session['social_identity'] = identity
    if User.objects.filter(email__iexact=identity['email']).exists():
        return redirect('accounts:social_link')
    return redirect('accounts:social_signup')


@require_http_methods(['GET', 'POST'])
def social_signup(request):
    identity = request.session.get('social_identity')
    if not identity or User.objects.filter(email__iexact=identity['email']).exists():
        return redirect('accounts:login')
    form = SocialSignupForm(request.POST or None, initial={'display_name': identity['name']})
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(identity['email'], None, is_active=True, **form.cleaned_data)
        SocialAccount.objects.create(user=user, provider=identity['provider'], subject=identity['subject'])
        del request.session['social_identity']
        login(request, user, backend=BACKEND)
        return redirect('accounts:dashboard')
    return render(request, 'accounts/social_signup.html', {'form': form, 'email': identity['email']})


@require_http_methods(['GET', 'POST'])
def social_link(request):
    """An account with this email exists: its password is needed once before linking."""
    identity = request.session.get('social_identity')
    if not identity:
        return redirect('accounts:login')
    label = social.PROVIDERS[identity['provider']]['label']
    form = SocialLinkForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(request, username=identity['email'], password=form.cleaned_data['password'])
        if user is None:
            form.add_error('password', 'That password is not correct.')
        else:
            SocialAccount.objects.create(user=user, provider=identity['provider'], subject=identity['subject'])
            del request.session['social_identity']
            login(request, user, backend=BACKEND)
            messages.success(request, f'{label} is now connected to your account.')
            return redirect('accounts:dashboard')
    return render(request, 'accounts/social_link.html', {'form': form, 'email': identity['email'], 'label': label})
