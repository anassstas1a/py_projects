import csv
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from openpyxl import Workbook

from apps.bugs.forms import BugCommentForm, BugForm
from apps.bugs.models import Bug, BugHistory
from apps.projects.models import GameVersion, Project
from apps.users.permissions import (
    ROLE_ADMIN,
    ROLE_DEVELOPER,
    ROLE_MANAGER,
    ROLE_TESTER,
    can_assign_bug,
    can_edit_bug,
    role_required,
    user_has_role,
)


@login_required
def bug_list(request):
    bugs = Bug.objects.select_related("project", "game_version", "assignee")
    return render(request, "bugs/bug_list.html", {"bugs": bugs})


@role_required(ROLE_TESTER, ROLE_MANAGER, ROLE_ADMIN)
def bug_create(request):
    if request.method == "POST":
        form = BugForm(request.POST, allow_status=False)

        if form.is_valid():
            bug = form.save(commit=False)
            bug.author = request.user
            bug.status = Bug.Status.NEW
            bug.save()

            BugHistory.objects.create(
                bug=bug,
                author=request.user,
                field_name="Создание",
                old_value="",
                new_value="Ошибка создана",
            )

            return redirect("bug_list")
    else:
        form = BugForm(allow_status=False)

    return render(
        request,
        "bugs/bug_form.html",
        {
            "form": form,
        },
    )
    if request.method == "POST":
        form = BugForm(request.POST)

        if form.is_valid():
            bug = form.save(commit=False)
            bug.author = request.user
            bug.save()

            BugHistory.objects.create(
                bug=bug,
                author=request.user,
                field_name="Создание",
                old_value="",
                new_value="Ошибка создана",
            )

            return redirect("bug_list")
    else:
        form = BugForm()

    return render(
        request,
        "bugs/bug_form.html",
        {
            "form": form,
        },
    )


@role_required(ROLE_TESTER, ROLE_MANAGER, ROLE_ADMIN)
def bug_update(request, bug_id):
    bug = get_object_or_404(Bug, id=bug_id)

    if not can_edit_bug(request.user, bug):
        raise PermissionDenied

    allow_status_edit = user_has_role(
        request.user,
        ROLE_MANAGER,
        ROLE_ADMIN,
    )

    if request.method == "POST":
        old_status = bug.get_status_display()
        old_priority = bug.get_priority_display()
        old_assignee = str(bug.assignee) if bug.assignee else "—"

        form = BugForm(
            request.POST,
            instance=bug,
            allow_status=allow_status_edit,
        )

        if form.is_valid():
            updated_bug = form.save(commit=False)

            if not updated_bug.author_id:
                updated_bug.author = request.user

            updated_bug.save()

            new_status = updated_bug.get_status_display()
            new_priority = updated_bug.get_priority_display()
            new_assignee = str(updated_bug.assignee) if updated_bug.assignee else "—"

            if old_status != new_status:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Статус",
                    old_value=old_status,
                    new_value=new_status,
                )

            if old_priority != new_priority:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Приоритет",
                    old_value=old_priority,
                    new_value=new_priority,
                )

            if old_assignee != new_assignee:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Исполнитель",
                    old_value=old_assignee,
                    new_value=new_assignee,
                )

            return redirect("bug_detail", bug_id=bug.id)
    else:
        form = BugForm(
            instance=bug,
            allow_status=allow_status_edit,
        )

    return render(
        request,
        "bugs/bug_form.html",
        {
            "form": form,
            "is_edit": True,
            "bug": bug,
        },
    )
    bug = get_object_or_404(Bug, id=bug_id)

    if not can_edit_bug(request.user, bug):
        raise PermissionDenied

    if request.method == "POST":
        old_status = bug.get_status_display()
        old_priority = bug.get_priority_display()
        old_assignee = str(bug.assignee) if bug.assignee else "—"

        form = BugForm(request.POST, instance=bug)

        if form.is_valid():
            updated_bug = form.save(commit=False)

            if not updated_bug.author_id:
                updated_bug.author = request.user

            updated_bug.save()

            new_status = updated_bug.get_status_display()
            new_priority = updated_bug.get_priority_display()
            new_assignee = str(updated_bug.assignee) if updated_bug.assignee else "—"

            if old_status != new_status:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Статус",
                    old_value=old_status,
                    new_value=new_status,
                )

            if old_priority != new_priority:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Приоритет",
                    old_value=old_priority,
                    new_value=new_priority,
                )

            if old_assignee != new_assignee:
                BugHistory.objects.create(
                    bug=updated_bug,
                    author=request.user,
                    field_name="Исполнитель",
                    old_value=old_assignee,
                    new_value=new_assignee,
                )

            return redirect("bug_detail", bug_id=bug.id)
    else:
        form = BugForm(instance=bug)

    return render(
        request,
        "bugs/bug_form.html",
        {
            "form": form,
            "is_edit": True,
            "bug": bug,
        },
    )


@role_required(ROLE_MANAGER, ROLE_ADMIN)
def bug_delete(request, bug_id):
    bug = get_object_or_404(Bug, id=bug_id)

    if request.method == "POST":
        bug.delete()
        return redirect("bug_list")

    return render(
        request,
        "bugs/bug_confirm_delete.html",
        {
            "bug": bug,
        },
    )


@login_required
def bug_detail(request, bug_id):
    bug = get_object_or_404(
        Bug.objects.select_related(
            "project",
            "game_version",
            "author",
            "assignee",
        ).prefetch_related(
            "comments__author",
            "history_entries__author",
        ),
        id=bug_id,
    )

    if request.method == "POST":
        comment_form = BugCommentForm(request.POST)

        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.bug = bug
            comment.author = request.user
            comment.save()

            return redirect("bug_detail", bug_id=bug.id)
    else:
        comment_form = BugCommentForm()

    developers = (
        User.objects.filter(
            groups__name__in=[
                ROLE_DEVELOPER,
                ROLE_MANAGER,
                ROLE_ADMIN,
            ],
            is_active=True,
        )
        .distinct()
        .order_by("username")
    )

    return render(
        request,
        "bugs/bug_detail.html",
        {
            "bug": bug,
            "comment_form": comment_form,
            "developers": developers,
            "can_edit_current_bug": can_edit_bug(request.user, bug),
            "can_assign_current_bug": can_assign_bug(request.user, bug),
        },
    )


@login_required
def project_versions_api(request, project_id):
    versions = GameVersion.objects.filter(project_id=project_id).order_by("-created_at")

    data = []

    for version in versions:
        if version.build_number:
            label = f"{version.version} ({version.build_number})"
        else:
            label = version.version

        data.append(
            {
                "id": version.id,
                "label": label,
            }
        )

    return JsonResponse({"versions": data})
