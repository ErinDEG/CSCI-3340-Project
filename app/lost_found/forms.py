from django import forms

from core.photo_forms import PhotoUploadMixin

from .models import ClaimMessage, Report


class ReportForm(PhotoUploadMixin, forms.ModelForm):
    class Meta:
        model = Report
        fields = ["item_name", "kind", "description", "location", "photo"]
        labels = {"kind": "Report type"}
        help_texts = {"photo": "Optional item photo, up to 8 MB."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # A Found report can have claims, so keep its type fixed after posting.
            self.fields.pop("kind")


class ReportFilterForm(forms.Form):
    q = forms.CharField(
        label="Search items", required=False, max_length=100, widget=forms.TextInput(attrs={"type": "search"}),
    )
    kind = forms.ChoiceField(
        label="Report type", required=False, choices=[("", "Lost and found"), *Report.Kind.choices],
    )
    status = forms.ChoiceField(
        choices=[("open", "Open"), ("resolved", "Resolved"), ("all", "Any status")],
    )
    location = forms.CharField(required=False, max_length=200)


class ClaimMessageForm(forms.ModelForm):
    class Meta:
        model = ClaimMessage
        fields = ["body"]
        labels = {"body": "Message"}
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
