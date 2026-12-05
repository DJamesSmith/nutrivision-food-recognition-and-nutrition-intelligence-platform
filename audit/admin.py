from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'event_type', 'actor_identifier', 'user', 'ip_address', 'description']
    list_filter = ['event_type', 'created_at']
    search_fields = ['actor_identifier', 'description', 'user__email']
    ordering = ['-created_at']

    # Audit logs are written by the app only — nobody can add or edit them in the admin.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
