import logging

from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods

from accounts.decorators import jwt_required, log_execution_time
from accounts.utils import error_response, success_response
from audit.models import AuditLog
from audit.services import log_event
from classification.inference import predict_image
from classification.models import Prediction
from classification.serializers import PredictionSerializer
from imaging.models import UploadedImage
from training.services import get_active_model_version

logger = logging.getLogger(__name__)


# POST /api/classification/predict/   (form field: image)
# Steps: check model -> save + validate image -> predict -> save prediction -> return result
@require_http_methods(["POST"])
@jwt_required
@log_execution_time
def predict_api(request):
    # 1. Is there a trained model?
    model_version = get_active_model_version()
    if model_version is None:
        return error_response("No active trained model is available yet. Please train a model first.", status=409)

    # 2. Save and validate the uploaded image.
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
              description="Image uploaded for prediction.",
              reference_model='UploadedImage', reference_id=uploaded_image.id)

    # 3. Run the CNN on the image.
    try:
        predicted_class, confidence, probabilities = predict_image(uploaded_image.image.path, model_version)
    except Exception as e:
        logger.exception("Prediction failed for user #%s: %s", request.user.id, e)
        return error_response("Prediction failed. Please try again shortly.", status=500)

    # 4. Save the prediction in the history.
    prediction = Prediction.objects.create(
        user=request.user,
        uploaded_image=uploaded_image,
        model_version=model_version,
        predicted_class=predicted_class,
        confidence=confidence,
        class_probabilities=probabilities,
    )

    log_event(AuditLog.EventType.PREDICTION_CREATED, user=request.user, request=request,
              description=f"Predicted '{predicted_class}' ({confidence:.2%}) using model {model_version.version}.",
              reference_model='Prediction', reference_id=prediction.id)

    data = PredictionSerializer(prediction, context={'request': request}).data
    return success_response("Prediction completed successfully.", data, status=201)


# GET /api/classification/history/?page=1&page_size=20
# Users see only their own predictions. Staff can add ?all=true to see everyone's.
@require_http_methods(["GET"])
@jwt_required
def history_api(request):
    predictions = Prediction.objects.select_related('model_version', 'uploaded_image')

    is_staff = request.user.is_staff or request.user.is_superuser
    if not (request.GET.get('all') == 'true' and is_staff):
        predictions = predictions.filter(user=request.user)

    try:
        page_number = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
    except ValueError:
        return error_response("page and page_size must be integers.")
    page_size = min(page_size, 100)

    paginator = Paginator(predictions, page_size)
    page_obj = paginator.get_page(page_number)

    data = {
        "results": PredictionSerializer(page_obj.object_list, many=True, context={'request': request}).data,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "count": paginator.count,
    }
    return success_response("Prediction history retrieved.", data)