import logging

from .models import AuditLog

logger = logging.getLogger(__name__)


# Finds the IP address of the person who made the request.
def get_client_ip(request):
    if request is None:
        return None
    # If the app runs behind a proxy, the real IP is in this header.
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


# Saves one row in the audit log. Every app calls this one function, e.g.
#     log_event(AuditLog.EventType.USER_LOGIN, user=user, request=request, description="dion@x.com logged in.")
def log_event(event_type, user=None, request=None, description='', metadata=None,
              actor_identifier='', reference_model='', reference_id=''):
    # Save who did it as text too, so the log still makes sense if the user is deleted later.
    if not actor_identifier and user is not None:
        actor_identifier = user.email

    if metadata is None:
        metadata = {}

    try:
        AuditLog.objects.create(
            event_type=event_type,
            user=user,
            actor_identifier=actor_identifier,
            description=description,
            ip_address=get_client_ip(request),
            metadata=metadata,
            reference_model=reference_model,
            reference_id=str(reference_id or ''),
        )
    except Exception:
        # Writing the log must never break the actual request, so we only report the problem.
        logger.exception("Could not write audit log entry: %s", event_type)
