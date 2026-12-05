from django.conf import settings
from django.db import models


# One row = one important thing that happened in the app (login, upload, prediction, training...).
class AuditLog(models.Model):

    # The list of event types we record.
    class EventType(models.TextChoices):
        USER_REGISTERED = 'USER_REGISTERED', 'User Registered'
        USER_LOGIN = 'USER_LOGIN', 'User Login'
        USER_LOGOUT = 'USER_LOGOUT', 'User Logout'
        LOGIN_FAILED = 'LOGIN_FAILED', 'Login Failed'
        IMAGE_UPLOADED = 'IMAGE_UPLOADED', 'Image Uploaded'
        PREDICTION_CREATED = 'PREDICTION_CREATED', 'Prediction Created'
        TRAINING_STARTED = 'TRAINING_STARTED', 'Training Started'
        TRAINING_COMPLETED = 'TRAINING_COMPLETED', 'Training Completed'
        TRAINING_FAILED = 'TRAINING_FAILED', 'Training Failed'
        MODEL_UPDATED = 'MODEL_UPDATED', 'Model Updated'

    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True)

    # SET_NULL: if the user is deleted, keep their log rows (just without the link).
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    actor_identifier = models.CharField(max_length=254, blank=True)    # e.g. the user's email, kept as plain text

    description = models.CharField(max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)              # extra details, e.g. {"validation_accuracy": 0.81}

    # Which object the event is about, e.g. reference_model="Prediction", reference_id="12".
    reference_model = models.CharField(max_length=100, blank=True)
    reference_id = models.CharField(max_length=64, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'audit_log'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', '-created_at']),
            models.Index(fields=['user', '-created_at']),
        ]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M:%S} {self.event_type} {self.actor_identifier}"
