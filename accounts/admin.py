from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ['-date_joined']
    list_display = ['email', 'phone_number', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined']
    list_filter = ['is_staff', 'is_active', 'is_email_verified', 'is_phone_verified']
    search_fields = ['email', 'phone_number', 'first_name', 'last_name']
    readonly_fields = ['date_joined', 'last_login']

    # Sections shown on the "edit user" page.
    fieldsets = (
        (None, {'fields': ('email', 'phone_number', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Verification', {'fields': ('is_email_verified', 'is_phone_verified')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    # Fields shown on the "add user" page.
    add_fieldsets = (
        (None, {
            'fields': ('email', 'phone_number', 'first_name', 'last_name', 'password1', 'password2')
            }),
        )