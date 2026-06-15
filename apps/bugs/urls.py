from django.urls import path
from apps.bugs.views import bug_create, bug_delete, bug_detail, bug_list, bug_update, project_versions_api

urlpatterns = [
    path("bugs/", bug_list, name="bug_list"),
    path("bugs/create/", bug_create, name="bug_create"),
    path("bugs/<int:bug_id>/", bug_detail, name="bug_detail"),
    path("bugs/<int:bug_id>/edit/", bug_update, name="bug_update"),
    path("bugs/<int:bug_id>/delete/", bug_delete, name="bug_delete"),
    path(
        "api/projects/<int:project_id>/versions/",
        project_versions_api,
        name="project_versions_api",
    ),
]
