from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.projects.models import GameVersion, Project


class Bug(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        IN_PROGRESS = "in_progress", "В работе"
        READY_FOR_TEST = "ready_for_test", "Готова к проверке"
        CLOSED = "closed", "Закрыта"
        REJECTED = "rejected", "Отклонена"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    class BugType(models.TextChoices):
        INTERFACE = "interface", "Интерфейс"
        LOGIC = "logic", "Логика"
        VISUAL = "visual", "Графика / визуал"
        AUDIO = "audio", "Аудио"
        NETWORK = "network", "Сеть"
        BALANCE = "balance", "Баланс"
        OTHER = "other", "Другое"

    title = models.CharField(max_length=255, verbose_name="Краткое название")
    description = models.TextField(verbose_name="Описание проблемы")
    steps_to_reproduce = models.TextField(
        blank=True, verbose_name="Шаги воспроизведения"
    )
    expected_result = models.TextField(blank=True, verbose_name="Ожидаемый результат")
    actual_result = models.TextField(blank=True, verbose_name="Фактический результат")

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="bugs",
        verbose_name="Проект",
    )
    game_version = models.ForeignKey(
        GameVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bugs",
        verbose_name="Версия игры",
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name="Статус",
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="Приоритет",
    )
    bug_type = models.CharField(
        max_length=20,
        choices=BugType.choices,
        default=BugType.OTHER,
        verbose_name="Тип ошибки",
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_bugs",
        verbose_name="Автор",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_bugs",
        verbose_name="Исполнитель",
    )

    deadline = models.DateField(null=True, blank=True, verbose_name="Срок исправления")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Ошибка"
        verbose_name_plural = "Ошибки"
        ordering = ["-created_at"]

    @property
    def is_overdue(self):
        if not self.deadline:
            return False

        if self.status in {self.Status.CLOSED, self.Status.REJECTED}:
            return False

        return self.deadline < timezone.localdate()

    def __str__(self):
        return self.title


class BugComment(models.Model):
    bug = models.ForeignKey(
        Bug,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Ошибка",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Автор",
    )
    text = models.TextField(verbose_name="Текст комментария")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Комментарий к ошибке"
        verbose_name_plural = "Комментарии к ошибкам"
        ordering = ["created_at"]

    def __str__(self):
        return f"Комментарий к #{self.bug_id}"


class BugHistory(models.Model):
    bug = models.ForeignKey(
        Bug,
        on_delete=models.CASCADE,
        related_name="history_entries",
        verbose_name="Ошибка",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Кто изменил",
    )
    field_name = models.CharField(max_length=100, verbose_name="Поле")
    old_value = models.TextField(blank=True, verbose_name="Старое значение")
    new_value = models.TextField(blank=True, verbose_name="Новое значение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата изменения")

    class Meta:
        verbose_name = "История изменений"
        verbose_name_plural = "История изменений"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.field_name}: {self.old_value} → {self.new_value}"
