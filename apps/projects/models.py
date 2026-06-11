from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=255, unique=True, verbose_name="Название")
    code = models.CharField(max_length=50, unique=True, verbose_name="Код проекта")
    description = models.TextField(blank=True, verbose_name="Описание")
    is_active = models.BooleanField(default=True, verbose_name="Активный")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["name"]

    def __str__(self):
        return self.name


class GameVersion(models.Model):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="versions",
        verbose_name="Проект",
    )
    version = models.CharField(max_length=100, verbose_name="Версия")
    build_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Номер сборки",
    )
    release_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата релиза",
    )
    is_active = models.BooleanField(default=True, verbose_name="Актуальная")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Версия игры"
        verbose_name_plural = "Версии игры"
        ordering = ["-created_at"]
        unique_together = ("project", "version", "build_number")

    def __str__(self):
        if self.build_number:
            return f"{self.version} ({self.build_number})"
        return self.version
