from django import forms

from .models import GroupMessage, StudyGroup


class StudyGroupFilterForm(forms.Form):
    q = forms.CharField(
        label="Search by course or group name", required=False, max_length=100,
        widget=forms.TextInput(attrs={"type": "search"}),
    )
    scope = forms.ChoiceField(
        label="Show", required=False, choices=[("", "All groups"), ("mine", "My groups")],
    )


class StudyGroupScheduleForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ["location", "starts_at", "ends_at"]
        labels = {"location": "Meetup location", "starts_at": "Start time", "ends_at": "End time"}
        widgets = {
            field: forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
            for field in ("starts_at", "ends_at")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in StudyGroupScheduleForm.Meta.fields:
            self.fields[field].required = True

    def clean(self):
        data = super().clean()
        start = data.get("starts_at")
        end = data.get("ends_at")
        if start and end and end <= start:
            self.add_error("ends_at", "The end time must be after the start time.")
        for field, value in (("starts_at", start), ("ends_at", end)):
            if value and not 2 <= value.year <= 9998:
                self.add_error(field, "Choose a year between 2 and 9998.")
        return data


class StudyGroupDetailsForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ["name", "course", "description"]
        labels = {"name": "Group name", "course": "Course or subject", "description": "Description (optional)"}
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class StudyGroupForm(StudyGroupScheduleForm):
    class Meta(StudyGroupScheduleForm.Meta):
        fields = [*StudyGroupDetailsForm.Meta.fields, *StudyGroupScheduleForm.Meta.fields]
        labels = {**StudyGroupScheduleForm.Meta.labels, **StudyGroupDetailsForm.Meta.labels}
        widgets = {**StudyGroupScheduleForm.Meta.widgets, **StudyGroupDetailsForm.Meta.widgets}


class GroupMessageForm(forms.ModelForm):
    class Meta:
        model = GroupMessage
        fields = ["body"]
        labels = {"body": "Message"}
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
