from django import forms

from .models import Announcement


class AnnouncementForm(forms.ModelForm):
    category = forms.ChoiceField(choices=Announcement.Category.choices, required=False)

    def clean_category(self):
        return self.cleaned_data["category"] or self.instance.category

    class Meta:
        model = Announcement
        fields = ["title", "category", "body"]
        labels = {"body": "Announcement"}
        widgets = {"body": forms.Textarea(attrs={"rows": 6})}
        help_texts = {"body": "Up to 3,000 characters. This post can be read by anyone."}
