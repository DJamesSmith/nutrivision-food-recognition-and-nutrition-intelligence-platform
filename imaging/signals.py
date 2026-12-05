from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from imaging.models import DatasetImage, UploadedImage

# Signals = functions Django runs automatically when something happens to a model.
# Here they keep the media folder clean: when a database row goes away (or its image is replaced),
# the image file on disk is deleted too.


def delete_file(field_file):
    if field_file and field_file.storage.exists(field_file.name):
        field_file.storage.delete(field_file.name)


# Runs after a DatasetImage / UploadedImage row is deleted (also when its whole Dataset is deleted).
@receiver(post_delete, sender=DatasetImage)
@receiver(post_delete, sender=UploadedImage)
def delete_image_file_on_row_delete(sender, instance, **kwargs):
    delete_file(instance.image)


# Runs before a row is saved: if the row already existed and got a new image, delete the old file.
@receiver(pre_save, sender=DatasetImage)
@receiver(pre_save, sender=UploadedImage)
def delete_old_image_on_replace(sender, instance, **kwargs):
    if not instance.pk:
        return      # a brand-new row, nothing to replace
    old_row = sender.objects.filter(pk=instance.pk).first()
    if old_row and old_row.image and old_row.image.name != instance.image.name:
        delete_file(old_row.image)