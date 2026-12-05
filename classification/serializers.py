from rest_framework import serializers

from classification.models import Prediction


class PredictionSerializer(serializers.ModelSerializer):
    uploaded_image_url = serializers.SerializerMethodField()
    model_version_label = serializers.CharField(source='model_version.version', read_only=True)

    class Meta:
        model = Prediction
        fields = ['id', 'uploaded_image_url', 'predicted_class', 'confidence', 'class_probabilities',
                  'model_version', 'model_version_label', 'created_at']

    # Full URL of the image, e.g. http://192.168.0.105:8000/media/uploaded_images/3/abc.jpg (used by the Flutter app).
    def get_uploaded_image_url(self, prediction):
        if not prediction.uploaded_image:
            return None
        url = prediction.uploaded_image.image.url
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(url)
        return url