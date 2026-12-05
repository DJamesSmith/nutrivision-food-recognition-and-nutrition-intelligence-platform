from django.contrib.auth.base_user import BaseUserManager


# Tells Django how to create users for our custom User model (email + phone number instead of username).
class CustomUserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, phone_number, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field is required.")
        if not phone_number:
            raise ValueError("The Phone number field is required.")

        email = self.normalize_email(email)
        user = self.model(email=email, phone_number=phone_number, **extra_fields)
        user.set_password(password)              # stores a hash, never the plain password
        user.full_clean(exclude=['password'])     # runs field validators (e.g. phone format)
        user.save(using=self._db)
        return user

    # Used by: python manage.py createsuperuser
    def create_superuser(self, email, phone_number, password=None, **extra_fields):
        extra_fields['is_staff'] = True
        extra_fields['is_superuser'] = True
        extra_fields['is_email_verified'] = True
        extra_fields['is_phone_verified'] = True
        return self.create_user(email, phone_number, password, **extra_fields)