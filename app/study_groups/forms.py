from django import forms

from .models import GroupMessage, StudyGroup


class StudyGroupForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ["name", "course", "description"]
        labels = {"name": "Group name", "course": "Course or subject"}
        help_texts = {"description": "Optional. This description is visible in the public directory."}
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class GroupMessageForm(forms.ModelForm):
    class Meta:
        model = GroupMessage
        fields = ["body"]
        labels = {"body": "Message"}
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
