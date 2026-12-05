import datetime
import uuid

import jwt
from django.conf import settings
from django.http import JsonResponse


# ------------------------------------------------------------------
# JSON responses
# Every API in this project answers in the same shape:
#     {"status": "success" or "error", "message": "...", "data": ...}
# ------------------------------------------------------------------

def success_response(message, data=None, status=200):
    return JsonResponse({"status": "success", "message": message, "data": data}, status=status)


def error_response(message, status=400, data=None):
    return JsonResponse({"status": "error", "message": message, "data": data}, status=status)


# ------------------------------------------------------------------
# JWT tokens
# access token  -> short life (minutes), sent with every API request
# refresh token -> long life (days), only used to get a new access token
# ------------------------------------------------------------------

def generate_access_token(user):
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "user_id": str(user.pk),
        "email": user.email,
        "token_type": "access",
        "jti": uuid.uuid4().hex,                     # unique id for this token
        "iat": now,                                  # issued at
        "exp": now + datetime.timedelta(minutes=settings.ACCESS_TOKEN_LIFETIME_MINUTES),   # expires at
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def generate_refresh_token(user):
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "user_id": str(user.pk),
        "email": user.email,
        "token_type": "refresh",
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + datetime.timedelta(days=settings.REFRESH_TOKEN_LIFETIME_DAYS),
    }
    return jwt.encode(payload, settings.JWT_REFRESH_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# Checks a token and returns (payload, error_message).
# If the token is fine: (payload, None).   If not: (None, "reason").
def decode_token(token, secret_key, expected_type):
    if not token:
        return None, "No token provided."

    try:
        payload = jwt.decode(token, secret_key, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None, "Token has expired."
    except jwt.InvalidTokenError:
        return None, "Token is invalid."

    if payload.get("token_type") != expected_type:
        return None, f"Expected a {expected_type} token."

    return payload, None


def decode_access_token(token):
    return decode_token(token, settings.JWT_SECRET_KEY, "access")


def decode_refresh_token(token):
    return decode_token(token, settings.JWT_REFRESH_SECRET_KEY, "refresh")


# ------------------------------------------------------------------
# Cookies — the tokens are stored in HTTP-only cookies, so JavaScript cannot read them.
# ------------------------------------------------------------------

def set_jwt_cookies(response, access_token, refresh_token=None):
    response.set_cookie(
        settings.JWT_ACCESS_COOKIE_NAME,
        access_token,
        max_age=settings.ACCESS_TOKEN_LIFETIME_MINUTES * 60,
        httponly=settings.JWT_COOKIE_HTTPONLY,
        secure=settings.JWT_COOKIE_SECURE,
        samesite=settings.JWT_COOKIE_SAMESITE,
        path='/',
    )
    if refresh_token:
        response.set_cookie(
            settings.JWT_REFRESH_COOKIE_NAME,
            refresh_token,
            max_age=settings.REFRESH_TOKEN_LIFETIME_DAYS * 24 * 60 * 60,
            httponly=settings.JWT_COOKIE_HTTPONLY,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAMESITE,
            path='/',
        )
    return response


def unset_jwt_cookies(response):
    response.delete_cookie(settings.JWT_ACCESS_COOKIE_NAME, path='/')
    response.delete_cookie(settings.JWT_REFRESH_COOKIE_NAME, path='/')
    return response