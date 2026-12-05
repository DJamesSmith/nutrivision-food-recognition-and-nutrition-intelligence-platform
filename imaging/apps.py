from django.apps import AppConfig


class ImagingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'imaging'
    verbose_name = 'Image & Dataset Management'

    # Loads imaging/signals.py when Django starts, so image files are deleted together with their database rows.
    # (This is the one import that must stay inside a function: Django requires signals to be loaded in ready(),
    # after all the models exist.)
    def ready(self):
        from imaging import signals  # noqa: F401