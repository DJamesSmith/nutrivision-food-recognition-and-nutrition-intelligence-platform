from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from classification.models import Prediction


# The upload page. The actual prediction happens in predict_api (called by jQuery from this page).
@never_cache
@login_required(login_url='accounts:login')
def predict_view(request):
    return render(request, 'classification/predict.html')


# The logged-in user's own predictions, 20 per page.
@never_cache
@login_required(login_url='accounts:login')
def history_view(request):
    predictions = Prediction.objects.filter(user=request.user).select_related('model_version')
    paginator = Paginator(predictions, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'classification/history.html', {'page_obj': page_obj})