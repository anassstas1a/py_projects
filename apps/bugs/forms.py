from django import forms

from apps.bugs.models import Bug, BugComment
from apps.projects.models import GameVersion


class BugForm(forms.ModelForm):
    class Meta:
        model = Bug
        fields = [
            "title",
            "description",
            "steps_to_reproduce",
            "expected_result",
            "actual_result",
            "project",
            "game_version",
            "status",
            "priority",
            "bug_type",
            "assignee",
            "deadline",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "steps_to_reproduce": forms.Textarea(attrs={"rows": 5}),
            "expected_result": forms.Textarea(attrs={"rows": 4}),
            "actual_result": forms.Textarea(attrs={"rows": 4}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, allow_status=False, **kwargs):
        super().__init__(*args, **kwargs)

        if not allow_status:
            self.fields.pop("status")

        self.fields["game_version"].queryset = GameVersion.objects.none()

        project_id = None

        if self.is_bound:
            project_id = self.data.get("project")
        elif self.instance.pk and self.instance.project_id:
            project_id = self.instance.project_id

        if project_id:
            self.fields["game_version"].queryset = GameVersion.objects.filter(
                project_id=project_id
            ).order_by("-created_at")

    def clean(self):
        cleaned_data = super().clean()

        project = cleaned_data.get("project")
        game_version = cleaned_data.get("game_version")

        if game_version and project and game_version.project_id != project.id:
            self.add_error(
                "game_version",
                "Выбранная версия не относится к указанному проекту.",
            )

        return cleaned_data


class BugCommentForm(forms.ModelForm):
    class Meta:
        model = BugComment
        fields = ["text"]
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Введите комментарий",
                }
            )
        }
