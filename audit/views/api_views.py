from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods

from accounts.decorators import jwt_required, staff_required
from accounts.utils import error_response, success_response
from audit.models import AuditLog
from audit.serializers import AuditLogSerializer


# GET /api/audit/logs/?event_type=USER_LOGIN&page=1&page_size=25   (staff only)
@require_http_methods(["GET"])
@jwt_required
@staff_required
def audit_log_list_api(request):
    logs = AuditLog.objects.select_related('user').all()

    event_type = request.GET.get('event_type')
    if event_type:
        logs = logs.filter(event_type=event_type)

    try:
        page_number = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 25))
    except ValueError:
        return error_response("page and page_size must be integers.")
    page_size = min(page_size, 100)     # never return more than 100 rows at once

    paginator = Paginator(logs, page_size)
    page_obj = paginator.get_page(page_number)

    data = {
        "results": AuditLogSerializer(page_obj.object_list, many=True).data,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "count": paginator.count,
    }
    return success_response("Audit logs retrieved.", data)
