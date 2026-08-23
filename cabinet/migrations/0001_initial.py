import decimal
import django.contrib.auth.models
import django.contrib.auth.validators
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]

    operations = [
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
                ("username", models.CharField(error_messages={"unique": "A user with that username already exists."}, help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.", max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name="username")),
                ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
                ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="email address")),
                ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
                ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
                ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
                ("role", models.CharField(choices=[("student", "Ученик"), ("teacher", "Преподаватель")], db_index=True, default="student", max_length=16, verbose_name="Роль")),
                ("target_score", models.PositiveSmallIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)], verbose_name="Цель в баллах")),
                ("desired_universities", models.TextField(blank=True, verbose_name="Желаемые вузы")),
                ("birth_date", models.DateField(blank=True, null=True, verbose_name="Дата рождения")),
                ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
                ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
            ],
            options={"verbose_name": "Пользователь", "verbose_name_plural": "Пользователи"},
            managers=[("objects", django.contrib.auth.models.UserManager())],
        ),
        migrations.CreateModel(
            name="Exam",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Название пробника")),
                ("description", models.TextField(blank=True, verbose_name="Описание")),
                ("instructions", models.TextField(blank=True, verbose_name="Инструкция")),
                ("is_published", models.BooleanField(db_index=True, default=False, verbose_name="Опубликован")),
                ("available_from", models.DateTimeField(blank=True, null=True, verbose_name="Доступен с")),
                ("available_until", models.DateTimeField(blank=True, null=True, verbose_name="Доступен до")),
                ("time_limit_minutes", models.PositiveSmallIntegerField(default=180, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(600)], verbose_name="Рекомендуемое время, минут")),
                ("max_attempts", models.PositiveSmallIntegerField(default=1, validators=[django.core.validators.MaxValueValidator(100)], verbose_name="Количество попыток (0 — без ограничений)")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="exams_created", to=settings.AUTH_USER_MODEL, verbose_name="Создал")),
            ],
            options={"verbose_name": "Пробник", "verbose_name_plural": "Пробники", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Lecture",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Название")),
                ("summary", models.TextField(blank=True, verbose_name="Краткое описание")),
                ("content", models.TextField(verbose_name="Конспект")),
                ("lesson_date", models.DateField(blank=True, null=True, verbose_name="Дата занятия")),
                ("material_url", models.URLField(blank=True, verbose_name="Ссылка на дополнительные материалы")),
                ("is_published", models.BooleanField(db_index=True, default=False, verbose_name="Опубликовано")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
                ("author", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lectures_created", to=settings.AUTH_USER_MODEL, verbose_name="Автор")),
            ],
            options={"verbose_name": "Лекция", "verbose_name_plural": "Лекции", "ordering": ["-lesson_date", "-created_at"]},
        ),
        migrations.CreateModel(
            name="Lesson",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Тема занятия")),
                ("starts_at", models.DateTimeField(verbose_name="Дата и время")),
                ("duration_minutes", models.PositiveSmallIntegerField(default=90, validators=[django.core.validators.MinValueValidator(15), django.core.validators.MaxValueValidator(480)], verbose_name="Продолжительность, минут")),
                ("location_or_link", models.CharField(blank=True, max_length=500, verbose_name="Место или ссылка")),
                ("description", models.TextField(blank=True, verbose_name="Описание")),
                ("is_cancelled", models.BooleanField(default=False, verbose_name="Отменено")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lessons_created", to=settings.AUTH_USER_MODEL, verbose_name="Создал")),
            ],
            options={"verbose_name": "Занятие", "verbose_name_plural": "Занятия", "ordering": ["starts_at"]},
        ),
        migrations.CreateModel(
            name="PlanItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Задача")),
                ("description", models.TextField(blank=True, verbose_name="Описание")),
                ("due_date", models.DateField(blank=True, null=True, verbose_name="Срок")),
                ("status", models.CharField(choices=[("planned", "Запланировано"), ("in_progress", "В работе"), ("done", "Выполнено")], db_index=True, default="planned", max_length=20, verbose_name="Статус")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("completed_at", models.DateTimeField(blank=True, null=True, verbose_name="Выполнено")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="plan_items_created", to=settings.AUTH_USER_MODEL, verbose_name="Создал")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="plan_items", to=settings.AUTH_USER_MODEL, verbose_name="Ученик")),
            ],
            options={"verbose_name": "Пункт плана", "verbose_name_plural": "Пункты плана", "ordering": ["due_date", "created_at"]},
        ),
        migrations.CreateModel(
            name="ExamQuestion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order", models.PositiveSmallIntegerField(default=1, verbose_name="Номер")),
                ("text", models.TextField(verbose_name="Условие")),
                ("correct_answer", models.CharField(max_length=500, verbose_name="Правильный ответ")),
                ("accepted_answers", models.TextField(blank=True, help_text="По одному варианту на строку.", verbose_name="Другие допустимые ответы")),
                ("points", models.DecimalField(decimal_places=2, default=1, max_digits=6, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.01"))], verbose_name="Первичные баллы")),
                ("explanation", models.TextField(blank=True, verbose_name="Разбор ответа")),
                ("case_sensitive", models.BooleanField(default=False, verbose_name="Учитывать регистр")),
                ("ignore_spaces", models.BooleanField(default=True, verbose_name="Игнорировать пробелы")),
                ("exam", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="questions", to="cabinet.exam", verbose_name="Пробник")),
            ],
            options={"verbose_name": "Задание пробника", "verbose_name_plural": "Задания пробника", "ordering": ["order", "id"]},
        ),
        migrations.CreateModel(
            name="ExamAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("started_at", models.DateTimeField(auto_now_add=True, verbose_name="Начато")),
                ("finished_at", models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="Завершено")),
                ("earned_points", models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name="Набрано первичных баллов")),
                ("max_points", models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name="Максимум первичных баллов")),
                ("score", models.PositiveSmallIntegerField(default=0, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)], verbose_name="Результат, 0–100")),
                ("exam", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attempts", to="cabinet.exam", verbose_name="Пробник")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="exam_attempts", to=settings.AUTH_USER_MODEL, verbose_name="Ученик")),
            ],
            options={"verbose_name": "Попытка пробника", "verbose_name_plural": "Попытки пробников", "ordering": ["-finished_at", "-started_at"]},
        ),
        migrations.CreateModel(
            name="ExamAnswer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("answer", models.TextField(blank=True, verbose_name="Ответ")),
                ("is_correct", models.BooleanField(default=False, verbose_name="Верно")),
                ("earned_points", models.DecimalField(decimal_places=2, default=0, max_digits=6, verbose_name="Получено баллов")),
                ("attempt", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="answers", to="cabinet.examattempt", verbose_name="Попытка")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="answers", to="cabinet.examquestion", verbose_name="Задание")),
            ],
            options={"verbose_name": "Ответ на задание", "verbose_name_plural": "Ответы на задания", "ordering": ["question__order", "question_id"]},
        ),
        migrations.AddConstraint(model_name="examanswer", constraint=models.UniqueConstraint(fields=("attempt", "question"), name="unique_answer_per_attempt_question")),
    ]
