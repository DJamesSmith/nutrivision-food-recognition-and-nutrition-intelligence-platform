from django.conf import settings

from training.models import ModelVersion


# Returns the model that should be used for predictions right now (or None if nothing is trained yet).
def get_active_model_version():
    return ModelVersion.objects.filter(is_active=True).order_by('-created_at').first()


# Makes this model version the active one. Only one version can be active at a time.
def activate_model_version(model_version):
    ModelVersion.objects.filter(is_active=True).update(is_active=False)    # switch all others off
    model_version.is_active = True
    model_version.save()


# Checks that a dataset can be trained on. Returns an error message, or None if everything is OK.
#   - at least 2 classes (a classifier needs at least two things to choose between)
#   - every class has at least MIN_IMAGES_PER_CLASS_FOR_TRAINING images
def check_dataset_for_training(dataset):
    distribution = list(dataset.get_class_distribution())

    if len(distribution) < 2:
        return f"Dataset '{dataset.name}' needs at least 2 classes to train a classifier (found {len(distribution)})."

    min_images = settings.MIN_IMAGES_PER_CLASS_FOR_TRAINING
    too_small = []
    for row in distribution:
        if row['count'] < min_images:
            too_small.append(f"{row['class_label']} ({row['count']})")

    if too_small:
        return f"Every class needs at least {min_images} images. Below threshold: {', '.join(too_small)}."

    return None