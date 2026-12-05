import json

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from accounts.decorators import jwt_required, staff_required
from accounts.utils import error_response, success_response
from audit.models import AuditLog
from audit.services import log_event
from imaging.models import Dataset
from training.models import ModelVersion, TrainingJob
from training.serializers import ModelVersionSerializer, TrainingJobSerializer
from training.services import activate_model_version, check_dataset_for_training
from training.tasks import train_model_task


# POST /api/training/train/   body: {"dataset_id": 1, "epochs": 10}
# Creates a TrainingJob and puts it in the Celery queue. Training itself runs later in the worker.
@require_http_methods(["POST"])
@jwt_required
@staff_required
def train_api(request):
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return error_response("Malformed JSON body.")

    dataset_id = body.get('dataset_id')
    if not dataset_id:
        return error_response("dataset_id is required.")
    dataset = get_object_or_404(Dataset, pk=dataset_id)

    error = check_dataset_for_training(dataset)
    if error:
        return error_response(error, status=409)

    epochs = body.get('epochs') or settings.DEFAULT_TRAINING_EPOCHS_HEAD
    try:
        epochs = int(epochs)
    except (TypeError, ValueError):
        return error_response("epochs must be a positive integer.")
    if epochs <= 0:
        return error_response("epochs must be a positive integer.")

    job = TrainingJob.objects.create(dataset=dataset, epochs=epochs, created_by=request.user)

    # .delay() sends the job to Redis and returns at once — the request does not wait for training.
    task = train_model_task.delay(job.id)
    job.task_id = task.id
    job.save(update_fields=['task_id'])     # save only task_id, so we never overwrite the status the worker is updating

    log_event(AuditLog.EventType.TRAINING_STARTED, user=request.user, request=request,
              description=f"Training queued for dataset '{dataset.name}' (job #{job.id}).",
              reference_model='TrainingJob', reference_id=job.id)

    return success_response("Model training has been queued.",
                            {"task_id": task.id, "training_job_id": job.id}, status=202)


# GET /api/training/jobs/
@require_http_methods(["GET"])
@jwt_required
@staff_required
def training_job_list_api(request):
    jobs = TrainingJob.objects.select_related('dataset').all()[:100]
    return success_response("Training jobs retrieved.", TrainingJobSerializer(jobs, many=True).data)


# GET /api/training/jobs/<id>/   (the job page calls this every few seconds to show progress)
@require_http_methods(["GET"])
@jwt_required
@staff_required
def training_job_detail_api(request, job_id):
    job = get_object_or_404(TrainingJob, pk=job_id)
    return success_response("Training job retrieved.", TrainingJobSerializer(job).data)


# GET /api/training/models/
@require_http_methods(["GET"])
@jwt_required
@staff_required
def model_version_list_api(request):
    versions = ModelVersion.objects.select_related('dataset').all()[:100]
    return success_response("Model versions retrieved.", ModelVersionSerializer(versions, many=True).data)


# POST /api/training/models/<id>/activate/  -> use this model version for predictions from now on
@require_http_methods(["POST"])
@jwt_required
@staff_required
def model_version_activate_api(request, version_id):
    version = get_object_or_404(ModelVersion, pk=version_id)
    activate_model_version(version)

    log_event(AuditLog.EventType.MODEL_UPDATED, user=request.user, request=request,
              description=f"Model version {version.version} manually activated.",
              reference_model='ModelVersion', reference_id=version.id)

    return success_response("Model version activated.", ModelVersionSerializer(version).data)