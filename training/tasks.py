from celery import shared_task

from training.ml_pipeline import train_efficientnet

# Flow:  Django view  ->  Redis queue  ->  Celery worker  ->  this task  ->  train_efficientnet()
# The web request only puts the job in the queue and returns immediately; the slow training runs here, in the worker.
# Start the worker with:   celery -A nutrivision_food_recognition worker -l info


@shared_task(name='training.train_model_task')
def train_model_task(training_job_id):
    return train_efficientnet(training_job_id)