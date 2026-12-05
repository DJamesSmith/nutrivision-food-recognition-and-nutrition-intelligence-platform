import numpy as np
import tensorflow as tf
from django.conf import settings
from tensorflow.keras.applications.efficientnet import preprocess_input

# Loading a .keras file takes a few seconds, so we keep the loaded model in memory and reuse it.
# Key = ModelVersion id. When an admin activates another version, the old one is thrown away.
loaded_models = {}


def get_keras_model(model_version):
    if model_version.id not in loaded_models:
        loaded_models.clear()
        loaded_models[model_version.id] = tf.keras.models.load_model(model_version.model_path)
    return loaded_models[model_version.id]


# Predicts the food in one image.
# Returns: (predicted_class, confidence, probabilities)
#   e.g. ("pizza", 0.94, {"apple_pie": 0.01, "pizza": 0.94, ...})
def predict_image(image_path, model_version):
    model = get_keras_model(model_version)

    # 1. Load the image the same way as during training: 224 x 224 x 3.
    image = tf.io.read_file(image_path)
    image = tf.image.decode_image(image, channels=3, expand_animations=False)
    image.set_shape([None, None, 3])
    image = tf.image.resize(image, settings.EFFICIENTNET_IMG_SIZE)
    image = preprocess_input(image)

    # 2. The model expects a batch of images, so make a batch of one: shape (1, 224, 224, 3).
    batch = tf.expand_dims(image, axis=0)

    # 3. Predict -> one probability per class.
    probabilities_array = model.predict(batch, verbose=0)[0]

    # 4. Turn the numbers into class names.
    probabilities = {}
    for index, label in enumerate(model_version.class_labels):
        probabilities[label] = float(probabilities_array[index])

    best_index = int(np.argmax(probabilities_array))
    predicted_class = model_version.class_labels[best_index]
    confidence = float(probabilities_array[best_index])

    return predicted_class, confidence, probabilities