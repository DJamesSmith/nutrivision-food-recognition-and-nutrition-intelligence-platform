import uuid

from django.conf import settings
from django.db import models

from imaging.validators import validate_image_file


# Where a dataset image is saved: media/datasets/<dataset id>/<class label>/<random name>.jpg
def dataset_image_upload_path(instance, filename):
    ext = filename.split('.')[-1].lower()
    return f"datasets/{instance.dataset_id}/{instance.class_label}/{uuid.uuid4().hex}.{ext}"


# Where an image uploaded for prediction is saved: media/uploaded_images/<user id>/<random name>.jpg
def uploaded_image_upload_path(instance, filename):
    ext = filename.split('.')[-1].lower()
    return f"uploaded_images/{instance.user_id}/{uuid.uuid4().hex}.{ext}"


# A named collection of labelled images that we train a model on (e.g. "food-101").
class Dataset(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        READY = 'READY', 'Ready for Training'
        ARCHIVED = 'ARCHIVED', 'Archived'

    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_datasets')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'imaging_dataset'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_num_images(self):
        return self.images.count()

    # Number of different class labels, e.g. 101 for food-101.
    def get_num_classes(self):
        return self.images.values('class_label').distinct().count()

    # How many images each class has, e.g. [{'class_label': 'pizza', 'count': 100}, ...]
    def get_class_distribution(self):
        return self.images.values('class_label').annotate(count=models.Count('id')).order_by('class_label')


# One training image + its label (the label is the food name, e.g. "pizza").
class DatasetImage(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=dataset_image_upload_path, validators=[validate_image_file])
    class_label = models.CharField(max_length=100, db_index=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='uploaded_dataset_images')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'imaging_dataset_image'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['dataset', 'class_label'])]

    def __str__(self):
        return f"{self.dataset.name} / {self.class_label} / {self.image.name}"


# An image a user uploads to get a prediction (not part of any dataset).
class UploadedImage(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='uploaded_images')
    image = models.ImageField(upload_to=uploaded_image_upload_path, validators=[validate_image_file])
    original_filename = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=100, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'imaging_uploaded_image'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', '-created_at'])]

    def __str__(self):
        return f"{self.user_id} / {self.image.name}"