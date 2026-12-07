import os

from celery import Celery

# Celery runs long jobs (model training) in a separate worker process, using Redis as the message queue.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nutrivision_food_recognition.settings')

app = Celery('nutrivision_food_recognition')

# Read every setting that starts with CELERY_ from settings.py (e.g. CELERY_BROKER_URL).
app.config_from_object('django.conf:settings', namespace='CELERY')

# Find tasks.py in every installed app (this is how training/tasks.py is found).
app.autodiscover_tasks()


# Quick test that the worker is running:
#     celery -A nutrivision_food_recognition call nutrivision_food_recognition.celery.debug_task
@app.task(ignore_result=True)
def debug_task():
    print("Celery worker is working.")