from django.contrib import admin
from django.urls import include, path
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse


@login_required
def home(request):
    return HttpResponse('Game Bug Tracker')

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home),
    path("", include("apps.users.urls")),
]
