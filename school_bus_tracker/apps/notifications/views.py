from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import NotificationLog


@login_required
def notification_logs(request):
    if not request.user.is_school_admin:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden()

    school = request.user.school
    logs = NotificationLog.objects.filter(
        trip__bus__school=school
    ).order_by('-created_at')[:100]

    return render(request, 'notifications/logs.html', {'logs': logs, 'school': school})
