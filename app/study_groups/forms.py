from django import forms

from .models import StudyGroup


class StudyGroupForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ["name", "course"]
        labels = {"name": "Group name", "course": "Course or subject"}
