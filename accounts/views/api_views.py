import json
import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from accounts.decorators import jwt_required, log_execution_time
from accounts.models import User
from accounts.serializers import LoginSerializer, RegisterSerializer, UserSerializer
from accounts.utils import (decode_refresh_token, error_response, generate_access_token,
                            generate_refresh_token, set_jwt_cookies, success_response, unset_jwt_cookies)
from audit.models import AuditLog
from audit.services import log_event

logger = logging.getLogger(__name__)


# POST /api/accounts/register/
@csrf_exempt
@require_http_methods(["POST"])
@log_execution_time
def register_api(request):
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return error_response("Malformed JSON body.")

    serializer = RegisterSerializer(data=body)
    if not serializer.is_valid():
        return error_response("Validation failed.", data=serializer.errors)

    user = serializer.save()
    log_event(AuditLog.EventType.USER_REGISTERED, user=user, request=request,
              description=f"New account registered for {user.email}.")
    logger.info("API registration: %s", user.email)

    return success_response("Registration successful.", UserSerializer(user).data, status=201)


# POST /api/accounts/login/
@csrf_exempt
@require_http_methods(["POST"])
@log_execution_time
def login_api(request):
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return error_response("Malformed JSON body.")

    serializer = LoginSerializer(data=body)
    if not serializer.is_valid():
        return error_response("Validation failed.", data=serializer.errors)

    identifier = serializer.validated_data['identifier'].strip()
    password = serializer.validated_data['password']
    user = authenticate(request, identifier=identifier, password=password)

    if user is None:
        log_event(AuditLog.EventType.LOGIN_FAILED, request=request, actor_identifier=identifier,
                  description=f"Failed login attempt for identifier '{identifier}'.")
        return error_response("Authentication failed.", status=401)

    log_event(AuditLog.EventType.USER_LOGIN, user=user, request=request, description=f"{user.email} logged in.")

    response = success_response("Login successful.", {"user": UserSerializer(user).data})
    return set_jwt_cookies(response, generate_access_token(user), generate_refresh_token(user))


# POST /api/accounts/refresh/  -> gives a new access token using the refresh token cookie
@csrf_exempt
@require_http_methods(["POST"])
def refresh_api(request):
    refresh_token = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
    payload, error = decode_refresh_token(refresh_token)
    if error:
        return error_response(error, status=401)

    user = User.objects.filter(pk=payload.get("user_id")).first()
    if user is None:
        return error_response("User for this token no longer exists.", status=401)
    if not user.is_active:
        return error_response("This account is inactive.", status=403)

    response = success_response("Token refreshed.")
    return set_jwt_cookies(response, generate_access_token(user))


# POST /api/accounts/logout/
@csrf_exempt
@require_http_methods(["POST"])
@jwt_required
def logout_api(request):
    log_event(AuditLog.EventType.USER_LOGOUT, user=request.user, request=request,
              description=f"{request.user.email} logged out.")
    response = success_response("Logout successful.")
    return unset_jwt_cookies(response)


# GET /api/accounts/me/  -> details of the logged-in user
@require_http_methods(["GET"])
@jwt_required
def me_api(request):
    return success_response("Current user retrieved.", UserSerializer(request.user).data)