from django.contrib import admin

from classification.models import Prediction


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'predicted_class', 'confidence', 'model_version', 'created_at']
    list_filter = ['model_version', 'created_at']
    search_fields = ['predicted_class', 'user__email']

    # Predictions are only created by the predict API.
    def has_add_permission(self, request):
        return False