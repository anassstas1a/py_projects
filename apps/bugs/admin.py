from django.contrib import admin

from apps.bugs.models import Bug, BugComment, BugHistory


@admin.register(Bug)
class BugAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "project",
        "game_version",
        "status",
        "priority",
        "bug_type",
        "author",
        "assignee",
        "deadline",
        "created_at",
    )
    list_filter = (
        "status",
        "priority",
        "bug_type",
        "project",
        "created_at",
    )
    search_fields = (
        "title",
        "description",
        "expected_result",
        "actual_result",
    )
    autocomplete_fields = ("project", "game_version", "author", "assignee")


@admin.register(BugComment)
class BugCommentAdmin(admin.ModelAdmin):
    list_display = ("id", "bug", "author", "created_at")
    search_fields = ("text",)
    autocomplete_fields = ("bug", "author")


@admin.register(BugHistory)
class BugHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "bug", "field_name", "author", "created_at")
    search_fields = ("field_name", "old_value", "new_value")
    autocomplete_fields = ("bug", "author")
