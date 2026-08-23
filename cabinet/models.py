from __future__ import annotations

import re
from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Ученик"
        TEACHER = "teacher", "Преподаватель"

    role = models.CharField("Роль", max_length=16, choices=Role.choices, default=Role.STUDENT, db_index=True)
    target_score = models.PositiveSmallIntegerField("Цель в баллах", null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    desired_universities = models.TextField("Желаемые вузы", blank=True)
    birth_date = models.DateField("Дата рождения", null=True, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.TEACHER
        super().save(*args, **kwargs)

    @property
    def is_teacher(self) -> bool:
        return self.is_superuser or self.role == self.Role.TEACHER

    @property
    def is_student(self) -> bool:
        return not self.is_teacher and self.role == self.Role.STUDENT

    @property
    def display_name(self) -> str:
        return self.get_full_name().strip() or self.username

    @property
    def profile_completion(self) -> int:
        values = [self.first_name, self.last_name, self.target_score, self.desired_universities, self.birth_date]
        return round(sum(bool(value) for value in values) / len(values) * 100)


class Lecture(models.Model):
    title = models.CharField("Название", max_length=200)
    summary = models.TextField("Краткое описание", blank=True)
    content = models.TextField("Конспект")
    lesson_date = models.DateField("Дата занятия", null=True, blank=True)
    material_url = models.URLField("Ссылка на дополнительные материалы", blank=True)
    is_published = models.BooleanField("Опубликовано", default=False, db_index=True)
    author = models.ForeignKey(User, on_delete=models.PROTECT, related_name="lectures_created", verbose_name="Автор")
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        ordering = ["-lesson_date", "-created_at"]
        verbose_name = "Лекция"
        verbose_name_plural = "Лекции"

    def __str__(self):
        return self.title


class Lesson(models.Model):
    title = models.CharField("Тема занятия", max_length=200)
    starts_at = models.DateTimeField("Дата и время")
    duration_minutes = models.PositiveSmallIntegerField("Продолжительность, минут", default=90, validators=[MinValueValidator(15), MaxValueValidator(480)])
    location_or_link = models.CharField("Место или ссылка", max_length=500, blank=True)
    description = models.TextField("Описание", blank=True)
    is_cancelled = models.BooleanField("Отменено", default=False)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="lessons_created", verbose_name="Создал")
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        ordering = ["starts_at"]
        verbose_name = "Занятие"
        verbose_name_plural = "Занятия"

    def __str__(self):
        return f"{self.title} — {self.starts_at:%d.%m.%Y %H:%M}"

    @property
    def is_past(self):
        return self.starts_at < timezone.now()


class PlanItem(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Запланировано"
        IN_PROGRESS = "in_progress", "В работе"
        DONE = "done", "Выполнено"

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="plan_items", verbose_name="Ученик")
    title = models.CharField("Задача", max_length=200)
    description = models.TextField("Описание", blank=True)
    due_date = models.DateField("Срок", null=True, blank=True)
    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.PLANNED, db_index=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="plan_items_created", verbose_name="Создал")
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    completed_at = models.DateTimeField("Выполнено", null=True, blank=True)

    class Meta:
        ordering = ["due_date", "created_at"]
        verbose_name = "Пункт плана"
        verbose_name_plural = "Пункты плана"

    def __str__(self):
        return f"{self.student.display_name}: {self.title}"

    def set_status(self, status: str):
        if status not in self.Status.values:
            raise ValueError("Неизвестный статус")
        self.status = status
        self.completed_at = timezone.now() if status == self.Status.DONE else None
        self.save(update_fields=["status", "completed_at"])


class Exam(models.Model):
    title = models.CharField("Название пробника", max_length=200)
    description = models.TextField("Описание", blank=True)
    instructions = models.TextField("Инструкция", blank=True)
    is_published = models.BooleanField("Опубликован", default=False, db_index=True)
    available_from = models.DateTimeField("Доступен с", null=True, blank=True)
    available_until = models.DateTimeField("Доступен до", null=True, blank=True)
    time_limit_minutes = models.PositiveSmallIntegerField("Рекомендуемое время, минут", default=180, validators=[MinValueValidator(1), MaxValueValidator(600)])
    max_attempts = models.PositiveSmallIntegerField("Количество попыток (0 — без ограничений)", default=1, validators=[MaxValueValidator(100)])
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="exams_created", verbose_name="Создал")
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Пробник"
        verbose_name_plural = "Пробники"

    def __str__(self):
        return self.title

    @property
    def total_points(self):
        return self.questions.aggregate(total=models.Sum("points"))["total"] or Decimal("0")

    @property
    def is_open_now(self):
        now = timezone.now()
        return self.is_published and not (self.available_from and now < self.available_from) and not (self.available_until and now > self.available_until)

    def attempts_left_for(self, user):
        if self.max_attempts == 0:
            return None
        used = self.attempts.filter(student=user, finished_at__isnull=False).count()
        return max(self.max_attempts - used, 0)

    def can_be_taken_by(self, user):
        if not user.is_student or not self.is_open_now or not self.questions.exists():
            return False
        left = self.attempts_left_for(user)
        return left is None or left > 0


class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions", verbose_name="Пробник")
    order = models.PositiveSmallIntegerField("Номер", default=1)
    text = models.TextField("Условие")
    correct_answer = models.CharField("Правильный ответ", max_length=500)
    accepted_answers = models.TextField("Другие допустимые ответы", blank=True, help_text="По одному варианту на строку.")
    points = models.DecimalField("Первичные баллы", max_digits=6, decimal_places=2, default=1, validators=[MinValueValidator(Decimal("0.01"))])
    explanation = models.TextField("Разбор ответа", blank=True)
    case_sensitive = models.BooleanField("Учитывать регистр", default=False)
    ignore_spaces = models.BooleanField("Игнорировать пробелы", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Задание пробника"
        verbose_name_plural = "Задания пробника"

    def __str__(self):
        return f"{self.exam.title}, задание {self.order}"

    def _normalize(self, value):
        value = value.strip()
        if self.ignore_spaces:
            value = re.sub(r"\s+", "", value)
        return value if self.case_sensitive else value.casefold()

    def check_answer(self, value):
        answers = [self.correct_answer] + [a.strip() for a in self.accepted_answers.splitlines() if a.strip()]
        normalized = self._normalize(value)
        return any(normalized == self._normalize(answer) for answer in answers)


class ExamAttempt(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="attempts", verbose_name="Пробник")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="exam_attempts", verbose_name="Ученик")
    started_at = models.DateTimeField("Начато", auto_now_add=True)
    finished_at = models.DateTimeField("Завершено", null=True, blank=True, db_index=True)
    earned_points = models.DecimalField("Набрано первичных баллов", max_digits=8, decimal_places=2, default=0)
    max_points = models.DecimalField("Максимум первичных баллов", max_digits=8, decimal_places=2, default=0)
    score = models.PositiveSmallIntegerField("Результат, 0–100", default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])

    class Meta:
        ordering = ["-finished_at", "-started_at"]
        verbose_name = "Попытка пробника"
        verbose_name_plural = "Попытки пробников"

    def __str__(self):
        return f"{self.student.display_name} — {self.exam.title}: {self.score}"


class ExamAnswer(models.Model):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name="answers", verbose_name="Попытка")
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE, related_name="answers", verbose_name="Задание")
    answer = models.TextField("Ответ", blank=True)
    is_correct = models.BooleanField("Верно", default=False)
    earned_points = models.DecimalField("Получено баллов", max_digits=6, decimal_places=2, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["attempt", "question"], name="unique_answer_per_attempt_question")]
        ordering = ["question__order", "question_id"]
        verbose_name = "Ответ на задание"
        verbose_name_plural = "Ответы на задания"

    def __str__(self):
        return f"Ответ на задание {self.question.order}"
