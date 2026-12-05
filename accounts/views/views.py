import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache

from accounts.forms import LoginForm, RegistrationForm
from accounts.utils import generate_access_token, generate_refresh_token, set_jwt_cookies, unset_jwt_cookies
from audit.models import AuditLog
from audit.services import log_event
from classification.models import Prediction
from training.models import TrainingJob
from training.services import get_active_model_version

logger = logging.getLogger(__name__)


def home_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return render(request, 'accounts/home.html')


@never_cache
def register_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_event(AuditLog.EventType.USER_REGISTERED, user=user, request=request,
                      description=f"New account registered for {user.email}.")
            logger.info("New user registered: %s", user.email)
            messages.success(request, "Registration successful. Please log in.")
            return redirect('accounts:login')
        messages.error(request, "Please correct the errors below.")
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['identifier']
            password = form.cleaned_data['password']
            user = authenticate(request, identifier=identifier, password=password)

            if user is not None:
                login(request, user)        # session login (for the web pages)
                log_event(AuditLog.EventType.USER_LOGIN, user=user, request=request,
                          description=f"{user.email} logged in.")
                messages.success(request, f"Welcome back, {user.get_short_name()}.")

                # The pages also call our JWT-protected APIs with jQuery,
                # so we set the JWT cookies here as well.
                response = redirect('accounts:dashboard')
                return set_jwt_cookies(response, generate_access_token(user), generate_refresh_token(user))

            log_event(AuditLog.EventType.LOGIN_FAILED, request=request, actor_identifier=identifier,
                      description=f"Failed login attempt for identifier '{identifier}'.")
            messages.error(request, "Invalid credentials. Please try again.")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})


@never_cache
@login_required(login_url='accounts:login')
def logout_view(request):
    user = request.user
    logout(request)
    log_event(AuditLog.EventType.USER_LOGOUT, user=user, request=request,
              description=f"{user.email} logged out.")
    messages.info(request, "You have been logged out.")
    response = redirect('accounts:login')
    return unset_jwt_cookies(response)


@never_cache
@login_required(login_url='accounts:login')
def dashboard_view(request):
    my_predictions = Prediction.objects.filter(user=request.user)

    context = {
        'user': request.user,
        'total_predictions': my_predictions.count(),
        'recent_predictions': my_predictions.select_related('model_version')[:5],
        'active_model': get_active_model_version(),
        'latest_training_job': TrainingJob.objects.select_related('dataset').first(),
    }
    return render(request, 'accounts/dashboard.html', context)