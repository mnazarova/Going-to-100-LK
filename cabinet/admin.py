from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Exam, ExamAnswer, ExamAttempt, ExamQuestion, Lecture, Lesson, PlanItem, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Личный кабинет ЕГЭ", {"fields": ("role", "target_score", "desired_universities", "birth_date")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Личный кабинет ЕГЭ", {"fields": ("role", "first_name", "last_name", "target_score")}),)
    list_display = ("username", "first_name", "last_name", "role", "target_score", "is_active", "is_staff")
    list_filter = UserAdmin.list_filter + ("role",)


@admin.register(Lecture)
class LectureAdmin(admin.ModelAdmin):
    list_display = ("title", "lesson_date", "is_published", "author", "updated_at")
    list_filter = ("is_published", "lesson_date")
    search_fields = ("title", "summary", "content")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "starts_at", "duration_minutes", "is_cancelled")
    list_filter = ("is_cancelled", "starts_at")
    search_fields = ("title", "description", "location_or_link")


@admin.register(PlanItem)
class PlanItemAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "status", "due_date", "created_by")
    list_filter = ("status", "due_date")
    search_fields = ("title", "student__username", "student__last_name")


class ExamQuestionInline(admin.StackedInline):
    model = ExamQuestion
    extra = 0


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "available_from", "available_until")
    list_filter = ("is_published",)
    search_fields = ("title", "description")
    inlines = [ExamQuestionInline]


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "exam", "score", "earned_points", "finished_at")
    list_filter = ("exam", "finished_at")
    search_fields = ("student__username", "student__first_name", "student__last_name")


@admin.register(ExamAnswer)
class ExamAnswerAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "answer", "is_correct", "earned_points")
    list_filter = ("is_correct", "question__exam")
