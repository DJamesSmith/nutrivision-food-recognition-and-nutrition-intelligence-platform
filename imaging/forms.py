from django import forms

from imaging.models import Dataset


# Form on the "Create dataset" page.
class DatasetForm(forms.ModelForm):
    class Meta:
        model = Dataset
        fields = ['name', 'description']