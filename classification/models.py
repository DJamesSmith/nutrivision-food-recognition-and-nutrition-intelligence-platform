from django.conf import settings
from django.db import models

from imaging.models import UploadedImage
from training.models import ModelVersion


# One prediction: which image, which model, what food it predicted and how sure it was.
class Prediction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='predictions')

    # SET_NULL: keep the prediction in history even if the image is deleted later.
    uploaded_image = models.ForeignKey(UploadedImage, on_delete=models.SET_NULL, null=True, blank=True, related_name='predictions')

    # PROTECT: a model version that has predictions cannot be deleted.
    model_version = models.ForeignKey(ModelVersion, on_delete=models.PROTECT, related_name='predictions')

    predicted_class = models.CharField(max_length=150)
    confidence = models.FloatField()                                    # 0.0 to 1.0
    class_probabilities = models.JSONField(default=dict, blank=True)    # e.g. {"pizza": 0.94, "salad": 0.06}

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'classification_prediction'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', '-created_at'])]

    def __str__(self):
        return f"{self.predicted_class} ({self.confidence:.2%}) — {self.user}"