import os

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

# What Pillow should report for each allowed file extension.
EXTENSION_TO_FORMAT = {
    '.jpg': 'JPEG',
    '.jpeg': 'JPEG',
    '.png': 'PNG',
    '.webp': 'WEBP',
}


# Checks an uploaded image: allowed extension, not too big, and really an image.
# Used on the ImageField of DatasetImage and UploadedImage, so every upload path is checked the same way.
def validate_image_file(uploaded_file):
    # 1. Extension
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(f"Unsupported file extension '{ext}'. Allowed: {', '.join(settings.ALLOWED_IMAGE_EXTENSIONS)}.")

    # 2. Size
    max_bytes = settings.MAX_IMAGE_UPLOAD_SIZE_MB * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"Image exceeds the maximum allowed size of {settings.MAX_IMAGE_UPLOAD_SIZE_MB} MB.")

    # 3. Is it a real, undamaged image?
    try:
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        image.verify()
        detected_format = image.format
    except Exception:
        raise ValidationError("The uploaded file is not a valid or is a corrupted image.")
    finally:
        uploaded_file.seek(0)      # rewind so Django can save the file afterwards

    # 4. Does the content match the extension? (e.g. a PNG renamed to .jpg)
    expected_format = EXTENSION_TO_FORMAT.get(ext)
    if expected_format and detected_format != expected_format:
        raise ValidationError(f"File content does not match its extension (expected {expected_format}, got {detected_format}).")