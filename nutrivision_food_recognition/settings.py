import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

# Reads comma-separated value from .env
def env_list(name):
    value = os.getenv(name, "")
    return [item.strip() for item in value.split(",") if item.strip()]

SECRET_KEY = os.getenv("SECRET_KEY")
DEBUG = os.getenv("DEBUG", "True").strip().lower() == "true"
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '192.168.0.105']
# CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

AUTH_USER_MODEL = 'accounts.User'

# Our backend lets users log in with email OR phone number (accounts/backends.py)
AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailOrPhoneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'corsheaders',

    # Local apps
    'accounts',
    'audit',
    'imaging',
    'training',
    'classification',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',                                # added
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'nutrivision_food_recognition.urls'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'nutrivision_food_recognition.wsgi.application'
DATABASES = {
    "default": {
        "ENGINE":   "django.db.backends.postgresql",
        "NAME":     os.getenv("DB_NAME"),
        "USER":     os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST":     os.getenv("DB_HOST"),
        "PORT":     os.getenv("DB_PORT"),
    }
}


AUTH_PASSWORD_VALIDATORS = [
    { 'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator' },
    { 'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator' },
    { 'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator' },
    { 'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator' },
]


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ------------------------------- STATIC & MEDIA FILES -------------------------------

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Uploaded images are saved here:
#   media/datasets/<dataset_id>/<class_label>/...   training images
#   media/uploaded_images/<user_id>/...             images uploaded for prediction
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / "media"

# Image upload rules (checked in imaging/validators.py)
# (used by both the ModelForm and the DRF serializer paths).
ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
MAX_IMAGE_UPLOAD_SIZE_MB = 10

# Django rejects request bodies bigger than this (a little more than one image)
DATA_UPLOAD_MAX_MEMORY_SIZE = (MAX_IMAGE_UPLOAD_SIZE_MB + 2) * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = DATA_UPLOAD_MAX_MEMORY_SIZE


# ------------------------------- EMAIL -------------------------------
# Emails are printed in the terminal while developing.
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "noreply@nutrivision.local")

# ------------------------------- DJANGO REST FRAMEWORK -------------------------------
# We check the login ourselves with @jwt_required on each API view, so DRF's own authentication is off.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
}

# ------------------------------- CORS (other websites calling our API) -------------------------------

# CORS
CORS_ALLOW_ALL_ORIGINS = False                                  # Never True outside local/dev experimentation
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True

# ------------------------------- TRANSPORT / COOKIE SECURITY -------------------------------
# Cookies need HTTPS only in production (DEBUG=False).

SECURE_COOKIES = os.getenv("SECURE_COOKIES", str(not DEBUG)).lower() == "true"

SESSION_COOKIE_SECURE = SECURE_COOKIES
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

CSRF_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_HTTPONLY = False                        # must stay False: static/js/script.js reads the csrftoken cookie for AJAX calls
CSRF_COOKIE_SAMESITE = 'Lax'


SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'                            # nothing in this app is meant to be embedded in an iframe

SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "False").strip().lower() == "true"
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
SECURE_HSTS_PRELOAD = SECURE_HSTS_SECONDS > 0

# ------------------------------- JWT (see accounts/utils.py) -------------------------------

# JWT CONFIGURATION (custom implementation — see accounts/utils.py)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_REFRESH_SECRET_KEY = os.getenv("JWT_REFRESH_SECRET_KEY")
JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_LIFETIME_MINUTES = int(os.getenv("ACCESS_TOKEN_LIFETIME_MINUTES"))
REFRESH_TOKEN_LIFETIME_DAYS = int(os.getenv("REFRESH_TOKEN_LIFETIME_DAYS"))

JWT_ACCESS_COOKIE_NAME = "access_token"
JWT_REFRESH_COOKIE_NAME = "refresh_token"

# Cookies must be Secure in production (HTTPS). Kept False here because local dev over plain http:// on a LAN IP (192.168.0.105) is not HTTPS.
JWT_COOKIE_SECURE = not DEBUG                        # False on the local network (plain http), True in production
JWT_COOKIE_HTTPONLY = True                           # JavaScript cannot read the token
JWT_COOKIE_SAMESITE = "Lax"

# ------------------------------- REDIS - CELERY (background training) -------------------------------

# REDIS / CELERY
REDIS_URL = os.getenv("REDIS_URL")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND")
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
# Safety ceiling: EfficientNetB0 training jobs are long-running but must not be allowed to hang a worker forever.
CELERY_TASK_TIME_LIMIT = 60 * 60 * 6    # stop a training job after 6 hours
CELERY_WORKER_PREFETCH_MULTIPLIER = 1   # a worker takes one training job per worker slot at a time

# ----------------- DEEP LEARNING / EFFICIENTNETB0 TRAINING (training/ml_pipeline.py) -----------------

# Trained model artifacts live outside MEDIA_ROOT — they are never directly served/downloaded, only loaded by the prediction pipeline via
# ModelVersion.model_path (training.services.get_active_model_version()), so no path is ever hard-coded elsewhere in the project.
TRAINED_MODELS_DIR = BASE_DIR / "trained_models"            # trained_models/v1/model.keras, v2/...
TRAINED_MODELS_DIR.mkdir(exist_ok=True)

EFFICIENTNET_IMG_SIZE = (224, 224)                  # EfficientNetB0 expects 224 x 224 images
EFFICIENTNET_INPUT_SHAPE = (224, 224, 3)            # 3 = red, green, blue

DEFAULT_TRAINING_BATCH_SIZE = 32
DEFAULT_TRAINING_EPOCHS_HEAD = 10                   # epochs for training our last layer
DEFAULT_TRAINING_EPOCHS_FINE_TUNE = 5               # extra epochs for fine-tuning (0 = skip fine-tuning)
DEFAULT_VALIDATION_SPLIT = 0.2                      # 20% of the images are used for validation

# A class needs at least this many images before a dataset is considered trainable — keeps a lopsided/incomplete dataset from silently producing a useless model.
MIN_IMAGES_PER_CLASS_FOR_TRAINING = 10              # every class needs at least this many images

# ----------------------------------- LOGGING -----------------------------------
# Log messages go to the terminal and to logs/application.log
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {module}.{funcName} — {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / "application.log",
            'maxBytes': 5 * 1024 * 1024,                 # start a new file after 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    # Our apps' loggers (accounts, training, ...) all use these root settings
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Notes
# https://docs.google.com/document/d/1Y-e8oCHilRkvqHk4AQ708F7qr41YwVBQiuSXz4GpBg4/edit?tab=t.tvxbav9ccyxo

# Dataset taken from:
# https://www.kaggle.com/datasets/dansbecker/food-101
# https://www.kaggle.com/datasets/trolukovich/food11-image-dataset

# NOTE:
# psql -U django_user -d nutrivision_db
# DROP DATABASE nutrivision_db
# CREATE DATABASE nutrivision_db OWNER django_user;
# python manage.py createsuperuser

# Run this command for running on localhost in flutter app (Means: Django, listen for connections coming through any network interface on port 8000):
# python manage.py runserver 0.0.0.0:8000

# how to find my Mac's IP ?
# ipconfig getifaddr en0
# 192.168.0.105
# This change is to be made in flutter app's baseurl, django's settings.py

# python manage.py import_food101 /Users/user/Desktop/Datasets/food-101/images --owner-email admin@gmail.com --dataset-name "food-101" --limit-per-class 100
# python manage.py import_food101 /Users/user/Desktop/Datasets/food-102/training --owner-email admin@gmail.com --dataset-name "food-102" --limit-per-class 100

# redis-server
# celery -A nutrivision_food_recognition worker -l info

# source ../learning_django/env_image_classification_main/env_image_processing/bin/activate