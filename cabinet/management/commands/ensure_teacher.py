import os
from django.core.management.base import BaseCommand
from cabinet.models import User


class Command(BaseCommand):
    help = "Идемпотентно создаёт преподавателя из переменных окружения."

    def handle(self, *args, **options):
        username = os.getenv("TEACHER_USERNAME", "").strip()
        password = os.getenv("TEACHER_PASSWORD", "")
        if not username or not password:
            self.stdout.write(self.style.WARNING("TEACHER_USERNAME/TEACHER_PASSWORD не заданы — создание пропущено."))
            return
        user, created = User.objects.get_or_create(username=username)
        user.role = User.Role.TEACHER
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.first_name = os.getenv("TEACHER_FIRST_NAME", user.first_name)
        user.last_name = os.getenv("TEACHER_LAST_NAME", user.last_name)
        user.email = os.getenv("TEACHER_EMAIL", user.email)
        reset = os.getenv("RESET_TEACHER_PASSWORD", "false").lower() in {"1", "true", "yes"}
        if created or reset:
            user.set_password(password)
        user.save()
        action = "создан" if created else "проверен/обновлён"
        self.stdout.write(self.style.SUCCESS(f"Преподаватель {username} {action}."))
