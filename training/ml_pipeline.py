import logging
from pathlib import Path

import numpy as np
import tensorflow as tf
from django.conf import settings
from django.utils import timezone
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.applications.efficientnet import preprocess_input
from tensorflow.keras.optimizers import Adam

from accounts.decorators import log_execution_time
from audit.models import AuditLog
from audit.services import log_event
from training.models import ModelVersion, TrainingJob
from training.services import activate_model_version, check_dataset_for_training

logger = logging.getLogger(__name__)

# ============================================================================
# HOW TRAINING WORKS (read top to bottom)
#
#   train_efficientnet(job_id)            <- called by the Celery worker (training/tasks.py)
#     Step 1. get_image_paths_and_labels  -> list of image files + a number for each class
#     Step 2. train_test_split            -> 80% for training, 20% for validation
#     Step 3. make_dataset                -> TensorFlow loads + resizes the images in batches
#     Step 4. build_model                 -> EfficientNetB0 (pre-trained on ImageNet) + our own last layer
#     Step 5. model.fit                   -> train only our last layer (the base is frozen)
#     Step 6. fine_tune                   -> (optional) also train the top 20 layers of the base, slowly
#     Step 7. evaluate_model              -> precision / recall / F1 on the validation images
#     Step 8. model.save                  -> trained_models/v<N>/model.keras
#     Step 9. ModelVersion + activate     -> save the results in the database, use the new model for predictions
# ============================================================================


# Step 1: read the dataset from the database.
# Returns:
#   paths        -> ['media/datasets/1/pizza/a.jpg', ...]
#   labels       -> [7, ...]                         (the class number of each image)
#   class_labels -> ['apple_pie', ..., 'pizza', ...]  (position in this list = class number = model output neuron)
def get_image_paths_and_labels(dataset):
    class_labels = sorted(set(dataset.images.values_list('class_label', flat=True)))

    paths = []
    labels = []
    for dataset_image in dataset.images.all():
        paths.append(dataset_image.image.path)
        labels.append(class_labels.index(dataset_image.class_label))

    return paths, labels, class_labels


# Opens one image file and turns it into what EfficientNetB0 expects: a 224 x 224 x 3 array.
def load_image(path, label):
    image = tf.io.read_file(path)
    image = tf.image.decode_image(image, channels=3, expand_animations=False)
    image.set_shape([None, None, 3])
    image = tf.image.resize(image, settings.EFFICIENTNET_IMG_SIZE)
    image = preprocess_input(image)
    return image, label


# Step 3: a tf.data.Dataset loads the images lazily, in batches of 32, instead of all at once into memory.
def make_dataset(paths, labels, shuffle):
    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))
    if shuffle:
        dataset = dataset.shuffle(buffer_size=len(paths), seed=42)
    dataset = dataset.map(load_image, num_parallel_calls=tf.data.AUTOTUNE)    # load several images in parallel
    dataset = dataset.batch(settings.DEFAULT_TRAINING_BATCH_SIZE)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)                              # prepare the next batch while the model trains
    return dataset


# Step 4: build the CNN.
#   input image -> data augmentation -> EfficientNetB0 (frozen) -> average pooling -> dropout -> softmax (one output per class)
def build_model(num_classes):
    # Pre-trained EfficientNetB0 without its original 1000-class output layer.
    base_model = EfficientNetB0(include_top=False, weights='imagenet', input_shape=settings.EFFICIENTNET_INPUT_SHAPE)
    base_model.trainable = False        # freeze it: keep what it already learned on ImageNet

    inputs = layers.Input(shape=settings.EFFICIENTNET_INPUT_SHAPE)

    # Data augmentation: random flips / rotations / zooms so the model sees more variety.
    # Keras only applies these while training — they are switched off automatically for predictions.
    x = layers.RandomFlip('horizontal')(inputs)
    x = layers.RandomRotation(0.1)(x)
    x = layers.RandomZoom(0.1)(x)

    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)      # turns the feature maps into one feature vector
    x = layers.Dropout(0.3)(x)                  # randomly drops 30% of values while training, to reduce overfitting
    outputs = layers.Dense(num_classes, activation='softmax')(x)    # one probability per food class

    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer=Adam(learning_rate=0.001),
                  loss='sparse_categorical_crossentropy',      # "sparse" because our labels are numbers, not one-hot vectors
                  metrics=['accuracy'])
    return model, base_model


# Step 6: unfreeze the last 20 layers of EfficientNetB0 and train a bit more with a very small learning rate.
def fine_tune(model, base_model, train_data, val_data, epochs):
    base_model.trainable = True
    for layer in base_model.layers[:-20]:
        layer.trainable = False

    model.compile(optimizer=Adam(learning_rate=0.00001),
                  loss='sparse_categorical_crossentropy',
                  metrics=['accuracy'])
    return model.fit(train_data, validation_data=val_data, epochs=epochs, verbose=2)


# Step 7: precision, recall and F1 on the validation images.
# "macro" = average over classes, so every food counts equally, even if some have fewer images.
def evaluate_model(model, val_data, val_labels):
    probabilities = model.predict(val_data)              # shape: (number of images, number of classes)
    predicted_labels = np.argmax(probabilities, axis=1)  # pick the class with the highest probability
    precision, recall, f1, _ = precision_recall_fscore_support(val_labels, predicted_labels, average='macro', zero_division=0)
    return float(precision), float(recall), float(f1)


# The full training run for one TrainingJob.
@log_execution_time
def train_efficientnet(job_id):
    job = TrainingJob.objects.get(pk=job_id)
    job.status = TrainingJob.Status.STARTED
    job.started_at = timezone.now()
    job.save()

    try:
        error = check_dataset_for_training(job.dataset)
        if error:
            raise ValueError(error)

        # Step 1
        paths, labels, class_labels = get_image_paths_and_labels(job.dataset)
        logger.info("Training job #%s: %s images, %s classes", job.id, len(paths), len(class_labels))

        # Step 2 — stratify keeps the same mix of classes in both parts.
        train_paths, val_paths, train_labels, val_labels = train_test_split(
            paths, labels, test_size=settings.DEFAULT_VALIDATION_SPLIT, random_state=42, stratify=labels)

        # Step 3 — validation data is NOT shuffled, so its order matches val_labels in Step 7.
        train_data = make_dataset(train_paths, train_labels, shuffle=True)
        val_data = make_dataset(val_paths, val_labels, shuffle=False)

        # Step 4
        model, base_model = build_model(num_classes=len(class_labels))

        # Step 5
        history = model.fit(train_data, validation_data=val_data, epochs=job.epochs, verbose=2)

        # Step 6
        if settings.DEFAULT_TRAINING_EPOCHS_FINE_TUNE > 0:
            history = fine_tune(model, base_model, train_data, val_data, settings.DEFAULT_TRAINING_EPOCHS_FINE_TUNE)

        # Results of the last epoch
        train_accuracy = float(history.history['accuracy'][-1])
        val_accuracy = float(history.history['val_accuracy'][-1])
        train_loss = float(history.history['loss'][-1])
        val_loss = float(history.history['val_loss'][-1])

        # Step 7
        precision, recall, f1 = evaluate_model(model, val_data, val_labels)

        # Step 8
        version_label = f"v{ModelVersion.objects.count() + 1}"
        model_folder = Path(settings.TRAINED_MODELS_DIR) / version_label
        model_folder.mkdir(parents=True, exist_ok=True)
        model_path = model_folder / "model.keras"
        model.save(model_path)

        # Step 9 — save results in the database
        job.status = TrainingJob.Status.COMPLETED
        job.completed_at = timezone.now()
        job.accuracy = train_accuracy
        job.validation_accuracy = val_accuracy
        job.loss = train_loss
        job.validation_loss = val_loss
        job.model_path = str(model_path)
        job.save()

        model_version = ModelVersion.objects.create(
            version=version_label,
            architecture='EfficientNetB0',
            dataset=job.dataset,
            training_job=job,
            class_labels=class_labels,
            num_classes=len(class_labels),
            accuracy=train_accuracy,
            validation_accuracy=val_accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1,
            model_path=str(model_path),
        )
        activate_model_version(model_version)

        log_event(AuditLog.EventType.TRAINING_COMPLETED, user=job.created_by,
                  description=f"Training completed for job #{job.id} — val_accuracy={val_accuracy:.4f}.",
                  reference_model='TrainingJob', reference_id=job.id,
                  metadata={'validation_accuracy': val_accuracy, 'validation_loss': val_loss})
        log_event(AuditLog.EventType.MODEL_UPDATED, user=job.created_by,
                  description=f"Model version {version_label} trained and activated.",
                  reference_model='ModelVersion', reference_id=model_version.id)
        return model_version.id

    except Exception as e:
        # Anything went wrong -> mark the job as FAILED and keep the error message to show on the job page.
        logger.exception("Training job #%s failed.", job_id)
        job.status = TrainingJob.Status.FAILED
        job.completed_at = timezone.now()
        job.error_message = str(e)[:2000]
        job.save()

        log_event(AuditLog.EventType.TRAINING_FAILED, user=job.created_by,
                  description=f"Training failed for job #{job.id}: {e}",
                  reference_model='TrainingJob', reference_id=job.id)
        raise