from django import forms

from apps.projects.models import GameVersion, Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "code", "description", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class GameVersionForm(forms.ModelForm):
    class Meta:
        model = GameVersion
        fields = ["version", "build_number", "release_date", "is_active"]
        widgets = {
            "version": forms.TextInput(attrs={"class": "form-control"}),
            "build_number": forms.TextInput(attrs={"class": "form-control"}),
            "release_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
