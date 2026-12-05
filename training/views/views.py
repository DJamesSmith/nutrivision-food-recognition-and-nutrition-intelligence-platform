from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache

from accounts.decorators import is_staff_user
from imaging.models import Dataset
from training.models import ModelVersion, TrainingJob


# Page with the "start training" form, the latest training jobs and the model versions (staff only).
@never_cache
@login_required(login_url='accounts:login')
@user_passes_test(is_staff_user, login_url='accounts:dashboard')
def training_dashboard_view(request):
    context = {
        'jobs': TrainingJob.objects.select_related('dataset').all()[:25],
        'model_versions': ModelVersion.objects.select_related('dataset').all()[:25],
        'datasets': Dataset.objects.all(),
    }
    return render(request, 'training/dashboard.html', context)


# One training job; the page checks the API every few seconds until the job is finished.
@never_cache
@login_required(login_url='accounts:login')
@user_passes_test(is_staff_user, login_url='accounts:dashboard')
def training_job_detail_view(request, job_id):
    job = get_object_or_404(TrainingJob, pk=job_id)
    return render(request, 'training/job_detail.html', {'job': job})