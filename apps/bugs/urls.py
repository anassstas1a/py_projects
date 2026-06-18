from django.urls import path
from apps.bugs.views import assign_bug, bug_create, bug_delete, bug_detail, bug_list, bug_update, my_tasks, project_versions_api, reported_bugs, take_bug

urlpatterns = [
    path("bugs/", bug_list, name="bug_list"),
    path("bugs/create/", bug_create, name="bug_create"),
    path("bugs/my-tasks/", my_tasks, name="my_tasks"),
    path("bugs/reported-by-me/", reported_bugs, name="reported_bugs"),
    path("bugs/<int:bug_id>/", bug_detail, name="bug_detail"),
    path("bugs/<int:bug_id>/edit/", bug_update, name="bug_update"),
    path("bugs/<int:bug_id>/delete/", bug_delete, name="bug_delete"),
    path("bugs/<int:bug_id>/take/", take_bug, name="take_bug"),
    path("bugs/<int:bug_id>/assign/", assign_bug, name="assign_bug"),
    path(
        "api/projects/<int:project_id>/versions/",
        project_versions_api,
        name="project_versions_api",
    ),
]
