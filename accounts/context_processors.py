from django.conf import settings


def email_verification(request):
    return {'require_email_verification': settings.REQUIRE_EMAIL_VERIFICATION}
