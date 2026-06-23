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


def get_open_bugs(queryset):
    return queryset.exclude(
        status__in=[
            Bug.Status.CLOSED,
            Bug.Status.REJECTED,
        ]
    )


def get_overdue_bugs(queryset):
    return queryset.filter(deadline__lt=timezone.localdate()).exclude(
        status__in=[
            Bug.Status.CLOSED,
            Bug.Status.REJECTED,
        ]
    )


def get_developer_allowed_statuses(bug):
    status_labels = dict(Bug.Status.choices)

    transitions = {
        Bug.Status.NEW: [
            Bug.Status.IN_PROGRESS,
        ],
        Bug.Status.IN_PROGRESS: [
            Bug.Status.READY_FOR_TEST,
        ],
    }

    allowed_values = transitions.get(bug.status, [])

    return [(value, status_labels.get(value, value)) for value in allowed_values]


@login_required
def home(request):
    return redirect("dashboard")


@login_required
def dashboard(request):
    projects = Project.objects.order_by("name")
    selected_project = request.GET.get("project")
    selected_project_obj = None

    bugs = Bug.objects.all()

    if selected_project:
        bugs = bugs.filter(project_id=selected_project)
        selected_project_obj = Project.objects.filter(id=selected_project).first()

    total_bugs = bugs.count()
    open_bugs = get_open_bugs(bugs).count()
    critical_bugs = bugs.filter(priority=Bug.Priority.CRITICAL).count()
    overdue_bugs = get_overdue_bugs(bugs).count()

    status_labels = dict(Bug.Status.choices)
    priority_labels = dict(Bug.Priority.choices)

    status_class_map = {
        Bug.Status.NEW: "bar-status-new",
        Bug.Status.IN_PROGRESS: "bar-status-in-progress",
        Bug.Status.READY_FOR_TEST: "bar-status-ready",
        Bug.Status.CLOSED: "bar-status-closed",
        Bug.Status.REJECTED: "bar-status-rejected",
    }

    priority_class_map = {
        Bug.Priority.LOW: "bar-priority-low",
        Bug.Priority.MEDIUM: "bar-priority-medium",
        Bug.Priority.HIGH: "bar-priority-high",
        Bug.Priority.CRITICAL: "bar-priority-critical",
    }

    status_stats_raw = (
        bugs.values("status").annotate(total=Count("id")).order_by("-total")
    )

    status_stats = [
        {
            "code": item["status"],
            "label": status_labels.get(item["status"], item["status"]),
            "total": item["total"],
            "percent": (round(item["total"] * 100 / total_bugs) if total_bugs else 0),
            "css_class": status_class_map.get(item["status"], "bar-default"),
        }
        for item in status_stats_raw
    ]

    priority_stats_raw = (
        bugs.values("priority").annotate(total=Count("id")).order_by("-total")
    )

    priority_stats = [
        {
            "code": item["priority"],
            "label": priority_labels.get(item["priority"], item["priority"]),
            "total": item["total"],
            "percent": (round(item["total"] * 100 / total_bugs) if total_bugs else 0),
            "css_class": priority_class_map.get(item["priority"], "bar-default"),
        }
        for item in priority_stats_raw
    ]

    if selected_project:
        project_stats = list(
            Project.objects.filter(id=selected_project).annotate(
                total_bugs=Count("bugs", distinct=True),
                open_bugs=Count(
                    "bugs",
                    filter=~Q(
                        bugs__status__in=[
                            Bug.Status.CLOSED,
                            Bug.Status.REJECTED,
                        ]
                    ),
                    distinct=True,
                ),
                critical_bugs=Count(
                    "bugs",
                    filter=Q(bugs__priority=Bug.Priority.CRITICAL),
                    distinct=True,
                ),
            )
        )
    else:
        project_stats = list(
            Project.objects.annotate(
                total_bugs=Count("bugs", distinct=True),
                open_bugs=Count(
                    "bugs",
                    filter=~Q(
                        bugs__status__in=[
                            Bug.Status.CLOSED,
                            Bug.Status.REJECTED,
                        ]
                    ),
                    distinct=True,
                ),
                critical_bugs=Count(
                    "bugs",
                    filter=Q(bugs__priority=Bug.Priority.CRITICAL),
                    distinct=True,
                ),
            ).order_by("-total_bugs", "name")
        )

    for project in project_stats:
        project.percent = (
            round(project.total_bugs * 100 / total_bugs) if total_bugs else 0
        )

    context = {
        "projects": projects,
        "selected_project": selected_project or "",
        "selected_project_obj": selected_project_obj,
        "total_bugs": total_bugs,
        "open_bugs": open_bugs,
        "critical_bugs": critical_bugs,
        "overdue_bugs": overdue_bugs,
        "status_stats": status_stats,
        "priority_stats": priority_stats,
        "project_stats": project_stats,
    }

    return render(request, "dashboard.html", context)


def get_filtered_bugs(request):
    bugs = Bug.objects.select_related(
        "project",
        "game_version",
        "author",
        "assignee",
    ).order_by("-created_at")

    status = request.GET.get("status")
    priority = request.GET.get("priority")
    project_id = request.GET.get("project")
    query = request.GET.get("q")
    assignee = request.GET.get("assignee")
    deadline_status = request.GET.get("deadline_status")
    state = request.GET.get("state")

    if status:
        bugs = bugs.filter(status=status)

    if priority:
        bugs = bugs.filter(priority=priority)

    if project_id:
        bugs = bugs.filter(project_id=project_id)

    if query:
        bugs = bugs.filter(Q(title__icontains=query) | Q(description__icontains=query))

    if assignee == "unassigned":
        bugs = bugs.filter(assignee__isnull=True)
    elif assignee:
        bugs = bugs.filter(assignee_id=assignee)

    if deadline_status == "overdue":
        bugs = get_overdue_bugs(bugs)

    elif deadline_status == "not_overdue":
        bugs = bugs.exclude(
            Q(deadline__lt=timezone.localdate())
            & ~Q(
                status__in=[
                    Bug.Status.CLOSED,
                    Bug.Status.REJECTED,
                ]
            )
        )

    if state == "open":
        bugs = bugs.exclude(
            status__in=[
                Bug.Status.CLOSED,
                Bug.Status.REJECTED,
            ]
        )

    elif state == "completed":
        bugs = bugs.filter(
            status__in=[
                Bug.Status.CLOSED,
                Bug.Status.REJECTED,
            ]
        )

    return bugs


@login_required
def bug_list(request):
    bugs = get_filtered_bugs(request)
    projects = Project.objects.order_by("name")

    assignees = (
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

    status = request.GET.get("status")
    priority = request.GET.get("priority")
    project_id = request.GET.get("project")
    query = request.GET.get("q")
    assignee = request.GET.get("assignee")
    deadline_status = request.GET.get("deadline_status")
    state = request.GET.get("state")

    context = {
        "bugs": bugs,
        "projects": projects,
        "assignees": assignees,
        "selected_status": status or "",
        "selected_priority": priority or "",
        "selected_project": project_id or "",
        "selected_assignee": assignee or "",
        "selected_deadline_status": deadline_status or "",
        "selected_state": state or "",
        "query": query or "",
        "status_choices": Bug.Status.choices,
        "priority_choices": Bug.Priority.choices,
    }

    return render(request, "bugs/bug_list.html", context)


@login_required
def export_bugs_csv(request):
    bugs = get_filtered_bugs(request)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="bugs_report_{timestamp}.csv"'
    )

    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")

    writer.writerow(
        [
            "ID",
            "Название",
            "Описание",
            "Проект",
            "Версия",
            "Статус",
            "Приоритет",
            "Тип ошибки",
            "Автор",
            "Исполнитель",
            "Срок исправления",
            "Дата создания",
            "Дата обновления",
        ]
    )

    for bug in bugs:
        writer.writerow(
            [
                bug.id,
                bug.title,
                bug.description,
                str(bug.project),
                str(bug.game_version) if bug.game_version else "",
                bug.get_status_display(),
                bug.get_priority_display(),
                bug.get_bug_type_display(),
                str(bug.author),
                str(bug.assignee) if bug.assignee else "",
                bug.deadline.strftime("%d.%m.%Y") if bug.deadline else "",
                bug.created_at.strftime("%d.%m.%Y %H:%M"),
                bug.updated_at.strftime("%d.%m.%Y %H:%M"),
            ]
        )

    return response


@login_required
def export_bugs_excel(request):
    bugs = get_filtered_bugs(request)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Ошибки"

    headers = [
        "ID",
        "Название",
        "Описание",
        "Проект",
        "Версия",
        "Статус",
        "Приоритет",
        "Тип ошибки",
        "Автор",
        "Исполнитель",
        "Срок исправления",
        "Дата создания",
        "Дата обновления",
    ]
    sheet.append(headers)

    for bug in bugs:
        sheet.append(
            [
                bug.id,
                bug.title,
                bug.description,
                str(bug.project),
                str(bug.game_version) if bug.game_version else "",
                bug.get_status_display(),
                bug.get_priority_display(),
                bug.get_bug_type_display(),
                str(bug.author),
                str(bug.assignee) if bug.assignee else "",
                bug.deadline.strftime("%d.%m.%Y") if bug.deadline else "",
                bug.created_at.strftime("%d.%m.%Y %H:%M"),
                bug.updated_at.strftime("%d.%m.%Y %H:%M"),
            ]
        )

    column_widths = {
        "A": 8,
        "B": 35,
        "C": 50,
        "D": 22,
        "E": 18,
        "F": 18,
        "G": 18,
        "H": 20,
        "I": 18,
        "J": 18,
        "K": 18,
        "L": 20,
        "M": 20,
    }

    for column, width in column_widths.items():
        sheet.column_dimensions[column].width = width

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="bugs_report_{timestamp}.xlsx"'
    )

    workbook.save(response)
    return response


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


@role_required(ROLE_DEVELOPER, ROLE_MANAGER, ROLE_ADMIN)
def take_bug(request, bug_id):
    bug = get_object_or_404(Bug, id=bug_id)

    if request.method != "POST":
        return redirect("bug_list")

    if bug.assignee:
        return redirect("bug_list")

    if bug.status in [Bug.Status.CLOSED, Bug.Status.REJECTED]:
        return redirect("bug_list")

    old_assignee = "—"
    old_status = bug.get_status_display()

    bug.assignee = request.user
    bug.status = Bug.Status.IN_PROGRESS
    bug.save()

    BugHistory.objects.create(
        bug=bug,
        author=request.user,
        field_name="Исполнитель",
        old_value=old_assignee,
        new_value=str(request.user),
    )

    if old_status != bug.get_status_display():
        BugHistory.objects.create(
            bug=bug,
            author=request.user,
            field_name="Статус",
            old_value=old_status,
            new_value=bug.get_status_display(),
        )

    return redirect(request.META.get("HTTP_REFERER", "/bugs/"))


@role_required(ROLE_TESTER, ROLE_MANAGER, ROLE_ADMIN)
def assign_bug(request, bug_id):
    bug = get_object_or_404(Bug, id=bug_id)

    if not can_assign_bug(request.user, bug):
        raise PermissionDenied

    if request.method == "POST":
        assignee_id = request.POST.get("assignee")
        old_assignee = str(bug.assignee) if bug.assignee else "—"

        if assignee_id:
            new_assignee = get_object_or_404(User, id=assignee_id)
            bug.assignee = new_assignee
            new_assignee_text = str(new_assignee)
        else:
            bug.assignee = None
            new_assignee_text = "—"

        if old_assignee != new_assignee_text:
            bug.save()

            BugHistory.objects.create(
                bug=bug,
                author=request.user,
                field_name="Исполнитель",
                old_value=old_assignee,
                new_value=new_assignee_text,
            )

    return redirect("bug_detail", bug_id=bug.id)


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


@role_required(ROLE_DEVELOPER, ROLE_MANAGER, ROLE_ADMIN)
def my_tasks(request):
    if request.method == "POST":
        bug_id = request.POST.get("bug_id")
        new_status = request.POST.get("status")

        bug = get_object_or_404(Bug, id=bug_id)

        if bug.assignee != request.user:
            raise PermissionDenied

        allowed_statuses = {value for value, _ in get_developer_allowed_statuses(bug)}

        if new_status not in allowed_statuses:
            raise PermissionDenied

        old_status = bug.get_status_display()
        bug.status = new_status
        bug.save()

        BugHistory.objects.create(
            bug=bug,
            author=request.user,
            field_name="Статус",
            old_value=old_status,
            new_value=bug.get_status_display(),
        )

        return redirect("my_tasks")

    bugs = (
        Bug.objects.select_related(
            "project",
            "game_version",
            "author",
            "assignee",
        )
        .filter(assignee=request.user)
        .order_by("-created_at")
    )

    for bug in bugs:
        bug.allowed_statuses = get_developer_allowed_statuses(bug)

    stats = {
        "total_bugs": bugs.count(),
        "open_bugs": get_open_bugs(bugs).count(),
        "critical_bugs": bugs.filter(priority=Bug.Priority.CRITICAL).count(),
    }

    return render(
        request,
        "bugs/my_tasks.html",
        {
            "bugs": bugs,
            "stats": stats,
        },
    )


@role_required(ROLE_TESTER, ROLE_MANAGER, ROLE_ADMIN)
def reported_bugs(request):
    if request.method == "POST":
        bug_id = request.POST.get("bug_id")
        new_status = request.POST.get("status")

        bug = get_object_or_404(
            Bug,
            id=bug_id,
            author=request.user,
        )

        if bug.status != Bug.Status.READY_FOR_TEST:
            raise PermissionDenied

        allowed_statuses = {
            Bug.Status.CLOSED,
            Bug.Status.IN_PROGRESS,
        }

        if new_status not in allowed_statuses:
            raise PermissionDenied

        old_status = bug.get_status_display()

        bug.status = new_status
        bug.save()

        BugHistory.objects.create(
            bug=bug,
            author=request.user,
            field_name="Статус",
            old_value=old_status,
            new_value=bug.get_status_display(),
        )

        return redirect("reported_bugs")

    bugs = (
        Bug.objects.select_related(
            "project",
            "game_version",
            "author",
            "assignee",
        )
        .filter(author=request.user)
        .order_by("-created_at")
    )

    stats = {
        "total_bugs": bugs.count(),
        "open_bugs": get_open_bugs(bugs).count(),
        "critical_bugs": bugs.filter(priority=Bug.Priority.CRITICAL).count(),
    }

    return render(
        request,
        "bugs/reported_bugs.html",
        {
            "bugs": bugs,
            "stats": stats,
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
