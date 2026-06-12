from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from apps.projects.forms import GameVersionForm, ProjectForm
from apps.projects.models import GameVersion, Project
from apps.users.permissions import ROLE_ADMIN, ROLE_MANAGER, role_required
from django.contrib.auth.decorators import login_required


@login_required
def project_list(request):
    projects = Project.objects.annotate(
        versions_count=Count("versions", distinct=True),
    ).order_by("name")

    return render(request, "projects/project_list.html", {"projects": projects})


@login_required
def project_detail(request, project_id):
    project = get_object_or_404(
        Project.objects.annotate(
            versions_count=Count("versions", distinct=True),
        ),
        id=project_id,
    )

    versions = project.versions.all().order_by("-created_at")

    context = {
        "project": project,
        "versions": versions,
    }
    return render(request, "projects/project_detail.html", context)


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save()
            return redirect("project_detail", project_id=project.id)
    else:
        form = ProjectForm()

    return render(request, "projects/project_form.html", {"form": form})


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def project_update(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            updated_project = form.save()
            return redirect("project_detail", project_id=updated_project.id)
    else:
        form = ProjectForm(instance=project)

    return render(
        request,
        "projects/project_form.html",
        {
            "form": form,
            "is_edit": True,
            "project": project,
        },
    )


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def project_delete(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == "POST":
        project.delete()
        return redirect("project_list")

    return render(
        request,
        "projects/project_confirm_delete.html",
        {"project": project},
    )


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def version_create(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == "POST":
        form = GameVersionForm(request.POST)
        if form.is_valid():
            version = form.save(commit=False)
            version.project = project
            version.save()
            return redirect("project_detail", project_id=project.id)
    else:
        form = GameVersionForm()

    return render(
        request,
        "projects/version_form.html",
        {
            "form": form,
            "project": project,
        },
    )


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def version_update(request, project_id, version_id):
    project = get_object_or_404(Project, id=project_id)
    version = get_object_or_404(GameVersion, id=version_id, project_id=project.id)

    if request.method == "POST":
        form = GameVersionForm(request.POST, instance=version)
        if form.is_valid():
            form.save()
            return redirect("project_detail", project_id=project.id)
    else:
        form = GameVersionForm(instance=version)

    return render(
        request,
        "projects/version_form.html",
        {
            "form": form,
            "project": project,
            "version": version,
            "is_edit": True,
        },
    )


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def version_delete(request, project_id, version_id):
    project = get_object_or_404(Project, id=project_id)
    version = get_object_or_404(GameVersion, id=version_id, project_id=project.id)

    if request.method == "POST":
        version.delete()
        return redirect("project_detail", project_id=project.id)

    return render(
        request,
        "projects/version_confirm_delete.html",
        {
            "project": project,
            "version": version,
        },
    )
