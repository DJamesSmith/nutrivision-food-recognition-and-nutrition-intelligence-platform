import re

from django.contrib.auth.backends import ModelBackend

from accounts.models import User

PHONE_PATTERN = r'^\+?[1-9]\d{7,14}$'


# Custom login check: the user can type either their email or their phone number.
# Django calls authenticate() whenever we call django.contrib.auth.authenticate(...).
class EmailOrPhoneBackend(ModelBackend):

    def authenticate(self, request, username=None, password=None, identifier=None, **kwargs):
        login_id = identifier or username       # the admin login form sends "username"
        if not login_id or not password:
            return None
        login_id = login_id.strip()

        # 1. Find the user by phone number or by email.
        if re.match(PHONE_PATTERN, login_id):
            user = User.objects.filter(phone_number=login_id).first()
        else:
            user = User.objects.filter(email__iexact=login_id).first()

        if user is None:
            return None

        # 2. Check the password and that the account is active.
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None