from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def inbox(request):
    notifications = Notification.objects.filter(recipient=request.user).select_related('actor', 'contract')
    return render(request, 'notifications/inbox.html', {'notifications': notifications})


@login_required
@require_POST
def mark_read(request, notification_id):
    notification = get_object_or_404(Notification, pk=notification_id, recipient=request.user)
    if notification.read_at is None:
        notification.read_at = timezone.now()
        notification.save(update_fields=('read_at',))
    return redirect(reverse('contracts:contract_detail', kwargs={'pk': notification.contract_id}))


@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, read_at__isnull=True).update(read_at=timezone.now())
    return redirect('notifications:inbox')


@login_required
def feed(request):
    """Unread notifications newer than ?after=<id>, polled by the page for pop-ups."""
    after = request.GET.get('after', '0')
    after = int(after) if after.isdigit() else 0
    items = list(Notification.objects.filter(recipient=request.user, read_at__isnull=True, pk__gt=after).order_by('-pk')[:3])
    response = JsonResponse({
        'latest': max([after] + [item.pk for item in items]),
        'items': [{
            'title': item.title, 'message': item.message,
            'url': reverse('contracts:contract_detail', kwargs={'pk': item.contract_id}),
        } for item in reversed(items)],
    })
    response['Cache-Control'] = 'private, no-store'
    return response
