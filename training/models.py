from django.conf import settings
from django.db import models

from imaging.models import Dataset


# One training run: which dataset, its status, and the results (accuracy / loss) when it finishes.
class TrainingJob(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'          # waiting in the queue
        STARTED = 'STARTED', 'Started'          # the worker is training
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    # PROTECT: a dataset that was used for training cannot be deleted.
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, related_name='training_jobs')
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    task_id = models.CharField(max_length=255, blank=True, db_index=True)     # the Celery task id
    epochs = models.PositiveIntegerField(default=10)

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    accuracy = models.FloatField(null=True, blank=True)
    validation_accuracy = models.FloatField(null=True, blank=True)
    loss = models.FloatField(null=True, blank=True)
    validation_loss = models.FloatField(null=True, blank=True)

    model_path = models.CharField(max_length=500, blank=True)
    error_message = models.TextField(blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='training_jobs')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'training_job'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', '-created_at'])]

    def __str__(self):
        return f"TrainingJob #{self.id} [{self.status}] — {self.dataset.name}"


# A trained model saved on disk (trained_models/v1/model.keras, v2, ...). Exactly one is "active" and used for predictions.
class ModelVersion(models.Model):
    version = models.CharField(max_length=32, unique=True)                   # "v1", "v2", ...
    architecture = models.CharField(max_length=100, default='EfficientNetB0')
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, related_name='model_versions')
    training_job = models.OneToOneField(TrainingJob, on_delete=models.SET_NULL, null=True, blank=True, related_name='model_version')

    # The class names in output order: the model's output number i means class_labels[i].
    class_labels = models.JSONField(default=list)
    num_classes = models.PositiveIntegerField()

    accuracy = models.FloatField(null=True, blank=True)
    validation_accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)

    model_path = models.CharField(max_length=500)
    is_active = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'training_model_version'
        ordering = ['-created_at']

    def __str__(self):
        if self.is_active:
            return f"{self.version} ({self.architecture}, active)"
        return f"{self.version} ({self.architecture}, inactive)"