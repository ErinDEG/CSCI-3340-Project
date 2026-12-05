from django import forms

from .models import Report


class ReportForm(forms.ModelForm): #builds and validates a form from the form model. ORM reads and writes the database
    class Meta: #this class serves as a configuration panel, Django specifically looks for the name "Meta"
        model = Report #which model to use, in this case, Report defined in models.py
        fields = ["item_name", "kind", "description", "location"] #fields that the user filling form is allowed to fill in
        labels = {"kind": "Report type"} #label shown to student
