import json

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from accounts.decorators import jwt_required, log_execution_time, staff_required
from accounts.utils import error_response, success_response
from audit.models import AuditLog
from audit.services import log_event
from imaging.models import Dataset, DatasetImage, UploadedImage
from imaging.serializers import DatasetImageSerializer, DatasetSerializer, UploadedImageSerializer


# GET  /api/imaging/datasets/  -> list all datasets
# POST /api/imaging/datasets/  -> create a dataset, body: {"name": "...", "description": "..."}
@require_http_methods(["GET", "POST"])
@jwt_required
@staff_required
def dataset_list_create_api(request):
    if request.method == 'GET':
        datasets = Dataset.objects.all()
        return success_response("Datasets retrieved.", DatasetSerializer(datasets, many=True).data)

    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return error_response("Malformed JSON body.")

    serializer = DatasetSerializer(data=body)
    if not serializer.is_valid():
        return error_response("Validation failed.", data=serializer.errors)

    dataset = serializer.save(created_by=request.user)
    return success_response("Dataset created.", DatasetSerializer(dataset).data, status=201)


# GET /api/imaging/datasets/<id>/  -> one dataset + how many images each class has
@require_http_methods(["GET"])
@jwt_required
@staff_required
def dataset_detail_api(request, dataset_id):
    dataset = get_object_or_404(Dataset, pk=dataset_id)
    data = DatasetSerializer(dataset).data
    data['class_distribution'] = list(dataset.get_class_distribution())
    return success_response("Dataset retrieved.", data)


# POST /api/imaging/datasets/<id>/images/  -> upload one training image (form fields: image, class_label)
@require_http_methods(["POST"])
@jwt_required
@staff_required
@log_execution_time
def dataset_image_upload_api(request, dataset_id):
    dataset = get_object_or_404(Dataset, pk=dataset_id)
    image_file = request.FILES.get('image')
    class_label = request.POST.get('class_label', '').strip()

    if not image_file:
        return error_response("No image file was provided.")
    if not class_label:
        return error_response("A class_label is required.")

    dataset_image = DatasetImage(dataset=dataset, class_label=class_label, uploaded_by=request.user, image=image_file)
    try:
        dataset_image.full_clean()      # runs validate_image_file (type, size, real image)
    except ValidationError as e:
        return error_response("Validation failed: " + "; ".join(e.messages))
    dataset_image.save()

    log_event(AuditLog.EventType.IMAGE_UPLOADED, user=request.user, request=request,
              description=f"Dataset image uploaded to '{dataset.name}' (class: {class_label}).",
              reference_model='DatasetImage', reference_id=dataset_image.id)

    return success_response("Image uploaded successfully.", DatasetImageSerializer(dataset_image).data, status=201)


# DELETE /api/imaging/datasets/<id>/images/<image_id>/
@require_http_methods(["DELETE"])
@jwt_required
@staff_required
def dataset_image_delete_api(request, dataset_id, image_id):
    dataset_image = get_object_or_404(DatasetImage, pk=image_id, dataset_id=dataset_id)
    dataset_image.delete()          # imaging/signals.py also deletes the file from disk
    return success_response("Image deleted.")


# POST /api/imaging/images/upload/  -> any logged-in user can upload an image (form field: image)
@require_http_methods(["POST"])
@jwt_required
@log_execution_time
def uploaded_image_create_api(request):
    image_file = request.FILES.get('image')
    if not image_file:
        return error_response("No image file was provided.")

    uploaded_image = UploadedImage(
        user=request.user,
        image=image_file,
        original_filename=image_file.name,
        content_type=image_file.content_type or '',
        file_size=image_file.size,
    )
    try:
        uploaded_image.full_clean()
    except ValidationError as e:
        return error_response("Validation failed: " + "; ".join(e.messages))
    uploaded_image.save()

    log_event(AuditLog.EventType.IMAGE_UPLOADED, user=request.user, request=request,
              description="User uploaded an image.",
              reference_model='UploadedImage', reference_id=uploaded_image.id)

    return success_response("Image uploaded successfully.", UploadedImageSerializer(uploaded_image).data, status=201)
