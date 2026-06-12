from django.urls import path

from apps.projects.views import (
    project_create,
    project_delete,
    project_detail,
    project_list,
    project_update,
    version_create,
    version_delete,
    version_update,
)

urlpatterns = [
    path("projects/", project_list, name="project_list"),
    path("projects/create/", project_create, name="project_create"),
    path("projects/<int:project_id>/", project_detail, name="project_detail"),
    path("projects/<int:project_id>/edit/", project_update, name="project_update"),
    path("projects/<int:project_id>/delete/", project_delete, name="project_delete"),
    path(
        "projects/<int:project_id>/versions/create/",
        version_create,
        name="version_create",
    ),
    path(
        "projects/<int:project_id>/versions/<int:version_id>/edit/",
        version_update,
        name="version_update",
    ),
    path(
        "projects/<int:project_id>/versions/<int:version_id>/delete/",
        version_delete,
        name="version_delete",
    ),
]
