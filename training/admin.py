from django.contrib import admin

from training.models import ModelVersion, TrainingJob


# Training jobs and model versions are created by the app, so the admin only shows them (no "Add" button).

@admin.register(TrainingJob)
class TrainingJobAdmin(admin.ModelAdmin):
    list_display = ['id', 'dataset', 'status', 'epochs', 'accuracy', 'validation_accuracy', 'created_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['dataset__name', 'task_id']

    def has_add_permission(self, request):
        return False


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ['version', 'architecture', 'dataset', 'num_classes', 'validation_accuracy', 'is_active', 'created_at']
    list_filter = ['is_active', 'architecture']
    search_fields = ['version', 'dataset__name']

    def has_add_permission(self, request):
        return False