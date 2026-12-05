import logging
import time
from functools import wraps

from django.conf import settings

from accounts.models import User
from accounts.utils import decode_access_token, error_response

logger = logging.getLogger(__name__)


# Used by the web pages: user_passes_test(is_staff_user) allows only staff/admin users.
def is_staff_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


# @jwt_required — put this on an API view to allow only logged-in users.
# It reads the access token from the cookie, checks it, and puts the user on request.user.
def jwt_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        token = request.COOKIES.get(settings.JWT_ACCESS_COOKIE_NAME)
        payload, error = decode_access_token(token)
        if error:
            return error_response(error, status=401)

        user = User.objects.filter(pk=payload.get("user_id")).first()
        if user is None:
            return error_response("User for this token no longer exists.", status=401)
        if not user.is_active:
            return error_response("This account is inactive.", status=403)

        request.user = user
        return view_func(request, *args, **kwargs)
    return wrapper


# @staff_required — put this under @jwt_required to allow only staff/admin users.
def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_staff_user(request.user):
            return error_response("Staff/admin privileges required.", status=403)
        return view_func(request, *args, **kwargs)
    return wrapper


# @log_execution_time — writes to the log how long a function took (used for prediction, upload, training).
def log_execution_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        seconds = time.time() - start
        logger.info("EXECUTION_TIME | %s took %.2f seconds", func.__name__, seconds)
        return result
    return wrapper