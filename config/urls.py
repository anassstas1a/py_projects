from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", RedirectView.as_view(url="/bugs/", permanent=False)),
    path("", include("apps.users.urls")),
    path("", include("apps.projects.urls")),
    path("", include("apps.bugs.urls")),
]
