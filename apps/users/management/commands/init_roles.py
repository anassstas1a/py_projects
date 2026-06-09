from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from apps.users.permissions import ALL_ROLES


class Command(BaseCommand):
    help = "Создает базовые роли пользователей"

    def handle(self, *args, **options):
        for role in ALL_ROLES:
            group, created = Group.objects.get_or_create(name=role)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Создана роль: {group.name}"))
            else:
                self.stdout.write(f"Роль уже существует: {group.name}")
