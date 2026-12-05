from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from accounts.decorators import is_staff_user
from audit.models import AuditLog


# Shows the audit log table (staff only), 25 rows per page, with an optional event type filter.
@never_cache
@login_required(login_url='accounts:login')
@user_passes_test(is_staff_user, login_url='accounts:dashboard')
def audit_log_view(request):
    logs = AuditLog.objects.select_related('user').all()

    event_type = request.GET.get('event_type', '')
    if event_type:
        logs = logs.filter(event_type=event_type)

    paginator = Paginator(logs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'event_types': AuditLog.EventType.choices,
        'selected_event_type': event_type,
    }
    return render(request, 'audit/audit_log_list.html', context)
