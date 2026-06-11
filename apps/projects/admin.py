from django.contrib import admin

from apps.projects.models import GameVersion, Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "is_active", "created_at")
    search_fields = ("name", "code")
    list_filter = ("is_active",)
    ordering = ("name",)


@admin.register(GameVersion)
class GameVersionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "project",
        "version",
        "build_number",
        "is_active",
        "release_date",
    )
    search_fields = ("version", "build_number", "project__name")
    list_filter = ("is_active", "project")
