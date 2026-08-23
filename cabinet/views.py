from decimal import Decimal, ROUND_HALF_UP
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Avg, Max, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from .decorators import student_required, teacher_required
from .forms import (
    ExamForm, ExamQuestionForm, ExamTakeForm, LectureForm, LessonForm,
    PlanItemForm, ProfileForm, StudentCreateForm, StudentEditForm,
    StudentPasswordResetForm,
)
from .models import Exam, ExamAnswer, ExamAttempt, ExamQuestion, Lecture, Lesson, PlanItem, User


def health(request):
    return HttpResponse("ok", content_type="text/plain")


def home(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")


@login_required
def dashboard(request):
    return _teacher_dashboard(request) if request.user.is_teacher else _student_dashboard(request)


def _student_dashboard(request):
    attempts = request.user.exam_attempts.filter(finished_at__isnull=False).select_related("exam").order_by("finished_at")
    stats = attempts.aggregate(avg=Avg("score"), best=Max("score"))
    open_plan = request.user.plan_items.exclude(status=PlanItem.Status.DONE)
    chart_points = [
        {"label": timezone.localtime(a.finished_at).strftime("%d.%m"), "score": a.score, "exam": a.exam.title}
        for a in attempts if a.finished_at
    ]
    return render(request, "cabinet/dashboard_student.html", {
        "next_lesson": Lesson.objects.filter(starts_at__gte=timezone.now(), is_cancelled=False).first(),
        "recent_lectures": Lecture.objects.filter(is_published=True)[:3],
        "open_plan_items": open_plan[:5], "open_plan_count": open_plan.count(),
        "attempt_count": attempts.count(), "average_score": round(stats["avg"] or 0),
        "best_score": stats["best"] or 0, "latest_attempt": attempts.last(),
        "chart_points": chart_points,
    })


def _teacher_dashboard(request):
    return render(request, "cabinet/dashboard_teacher.html", {
        "student_count": User.objects.filter(role=User.Role.STUDENT).count(),
        "active_student_count": User.objects.filter(role=User.Role.STUDENT, is_active=True).count(),
        "lecture_count": Lecture.objects.count(),
        "published_lecture_count": Lecture.objects.filter(is_published=True).count(),
        "exam_count": Exam.objects.count(),
        "upcoming_lessons": Lesson.objects.filter(starts_at__gte=timezone.now(), is_cancelled=False)[:5],
        "recent_attempts": ExamAttempt.objects.filter(finished_at__isnull=False).select_related("student", "exam")[:8],
    })


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Профиль сохранён."); return redirect("dashboard")
    return render(request, "cabinet/profile_form.html", {"form": form})


@login_required
def lecture_list(request):
    lectures = Lecture.objects.all() if request.user.is_teacher else Lecture.objects.filter(is_published=True)
    return render(request, "cabinet/lectures/list.html", {"lectures": lectures})


@login_required
def lecture_detail(request, pk):
    qs = Lecture.objects.all() if request.user.is_teacher else Lecture.objects.filter(is_published=True)
    return render(request, "cabinet/lectures/detail.html", {"lecture": get_object_or_404(qs, pk=pk)})


@login_required
def schedule_list(request):
    now = timezone.now()
    return render(request, "cabinet/schedule/list.html", {
        "upcoming_lessons": Lesson.objects.filter(starts_at__gte=now).order_by("starts_at"),
        "past_lessons": Lesson.objects.filter(starts_at__lt=now).order_by("-starts_at"),
    })


@student_required
def plan_list(request):
    items = request.user.plan_items.all()
    return render(request, "cabinet/plan/list.html", {
        "planned_items": items.filter(status=PlanItem.Status.PLANNED),
        "in_progress_items": items.filter(status=PlanItem.Status.IN_PROGRESS),
        "done_items": items.filter(status=PlanItem.Status.DONE),
    })


@student_required
@require_POST
def plan_set_status(request, pk):
    item = get_object_or_404(PlanItem, pk=pk, student=request.user)
    try:
        item.set_status(request.POST.get("status", "")); messages.success(request, "Статус задачи обновлён.")
    except ValueError:
        messages.error(request, "Не удалось изменить статус задачи.")
    return redirect("plan_list")


@login_required
def exam_list(request):
    exams = Exam.objects.prefetch_related("questions")
    if not request.user.is_teacher:
        exams = exams.filter(is_published=True)
    cards = []
    for exam in exams:
        if request.user.is_student:
            attempts = exam.attempts.filter(student=request.user, finished_at__isnull=False)
            cards.append({"exam": exam, "attempt_count": attempts.count(), "best_score": attempts.aggregate(best=Max("score"))["best"], "can_take": exam.can_be_taken_by(request.user), "attempts_left": exam.attempts_left_for(request.user)})
        else:
            cards.append({"exam": exam, "attempt_count": exam.attempts.filter(finished_at__isnull=False).count(), "best_score": None, "can_take": False, "attempts_left": None})
    return render(request, "cabinet/exams/list.html", {"exam_cards": cards})


@login_required
def exam_detail(request, pk):
    qs = Exam.objects.prefetch_related("questions")
    if not request.user.is_teacher:
        qs = qs.filter(is_published=True)
    exam = get_object_or_404(qs, pk=pk)
    if request.user.is_student:
        attempts = exam.attempts.filter(student=request.user, finished_at__isnull=False)
        can_take, left = exam.can_be_taken_by(request.user), exam.attempts_left_for(request.user)
    else:
        attempts = exam.attempts.filter(finished_at__isnull=False).select_related("student")[:20]
        can_take, left = False, None
    return render(request, "cabinet/exams/detail.html", {"exam": exam, "attempts": attempts, "can_take": can_take, "attempts_left": left})


@student_required
def exam_take(request, pk):
    exam = get_object_or_404(Exam.objects.prefetch_related("questions"), pk=pk, is_published=True)
    if not exam.can_be_taken_by(request.user):
        messages.error(request, "Пробник сейчас недоступен или попытки закончились.")
        return redirect("exam_detail", pk=exam.pk)
    form = ExamTakeForm(request.POST or None, exam=exam)
    rows = [(q, form[f"question_{q.pk}"]) for q in exam.questions.all()]
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            locked = Exam.objects.select_for_update().get(pk=exam.pk)
            if not locked.can_be_taken_by(request.user):
                messages.error(request, "Эта попытка уже была использована.")
                return redirect("exam_detail", pk=exam.pk)
            attempt = ExamAttempt.objects.create(exam=locked, student=request.user)
            earned, maximum = Decimal("0"), Decimal("0")
            for question in locked.questions.all():
                text = form.cleaned_data.get(f"question_{question.pk}", "")
                correct = question.check_answer(text)
                points = question.points if correct else Decimal("0")
                earned += points; maximum += question.points
                ExamAnswer.objects.create(attempt=attempt, question=question, answer=text, is_correct=correct, earned_points=points)
            score = int((earned / maximum * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if maximum else 0
            attempt.earned_points, attempt.max_points, attempt.score, attempt.finished_at = earned, maximum, score, timezone.now()
            attempt.save(update_fields=["earned_points", "max_points", "score", "finished_at"])
        messages.success(request, f"Пробник завершён. Результат: {score} из 100.")
        return redirect("attempt_result", pk=attempt.pk)
    return render(request, "cabinet/exams/take.html", {"exam": exam, "form": form, "question_rows": rows})


@login_required
def attempt_result(request, pk):
    attempt = get_object_or_404(ExamAttempt.objects.select_related("exam", "student").prefetch_related("answers__question"), pk=pk, finished_at__isnull=False)
    if not request.user.is_teacher and attempt.student_id != request.user.pk:
        raise PermissionDenied("Нельзя просматривать чужой результат.")
    return render(request, "cabinet/exams/result.html", {"attempt": attempt})


@teacher_required
def teacher_students(request):
    query = request.GET.get("q", "").strip()
    students = User.objects.filter(role=User.Role.STUDENT)
    if query:
        students = students.filter(Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
    return render(request, "cabinet/teacher/student_list.html", {"students": students.order_by("last_name", "first_name", "username"), "query": query})


@teacher_required
def teacher_student_create(request):
    form = StudentCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save(); messages.success(request, f"Ученик создан. Логин: {student.username}."); return redirect("teacher_student_detail", pk=student.pk)
    return _form_page(request, form, "Добавить ученика", "Создать ученика", reverse("teacher_students"), "Самостоятельной регистрации нет: передайте ученику логин и пароль лично.")


@teacher_required
def teacher_student_edit(request, pk):
    student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
    form = StudentEditForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Данные сохранены."); return redirect("teacher_student_detail", pk=pk)
    return _form_page(request, form, f"Редактировать: {student.display_name}", "Сохранить", reverse("teacher_student_detail", args=[pk]))


@teacher_required
def teacher_student_password(request, pk):
    student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
    form = StudentPasswordResetForm(request.POST or None, user=student)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Пароль изменён."); return redirect("teacher_student_detail", pk=pk)
    return _form_page(request, form, f"Новый пароль: {student.display_name}", "Изменить пароль", reverse("teacher_student_detail", args=[pk]), "Старый пароль посмотреть нельзя: хранится только защищённый хеш.")


@teacher_required
@require_POST
def teacher_student_toggle_active(request, pk):
    student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
    student.is_active = not student.is_active; student.save(update_fields=["is_active"])
    messages.success(request, "Статус аккаунта изменён.")
    return redirect("teacher_student_detail", pk=pk)


@teacher_required
def teacher_student_detail(request, pk):
    student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
    chrono = student.exam_attempts.filter(finished_at__isnull=False).select_related("exam").order_by("finished_at")
    stats = chrono.aggregate(avg=Avg("score"), best=Max("score"))
    points = [{"label": timezone.localtime(a.finished_at).strftime("%d.%m"), "score": a.score, "exam": a.exam.title} for a in chrono if a.finished_at]
    return render(request, "cabinet/teacher/student_detail.html", {
        "student": student, "attempts": chrono.order_by("-finished_at"), "plan_items": student.plan_items.all(),
        "average_score": round(stats["avg"] or 0), "best_score": stats["best"] or 0, "chart_points": points,
    })


@teacher_required
def teacher_lectures(request):
    return render(request, "cabinet/teacher/lecture_list.html", {"lectures": Lecture.objects.all()})


@teacher_required
def teacher_lecture_create(request):
    form = LectureForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.author = request.user; obj.save(); messages.success(request, "Лекция создана."); return redirect("teacher_lectures")
    return _form_page(request, form, "Новая лекция", "Создать лекцию", reverse("teacher_lectures"))


@teacher_required
def teacher_lecture_edit(request, pk):
    obj = get_object_or_404(Lecture, pk=pk); form = LectureForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Лекция сохранена."); return redirect("teacher_lectures")
    return _form_page(request, form, f"Редактировать: {obj.title}", "Сохранить", reverse("teacher_lectures"))


@teacher_required
def teacher_lecture_delete(request, pk):
    return _delete_page(request, get_object_or_404(Lecture, pk=pk), "лекцию", reverse("teacher_lectures"))


@teacher_required
def teacher_lessons(request):
    return render(request, "cabinet/teacher/lesson_list.html", {"lessons": Lesson.objects.order_by("-starts_at")})


@teacher_required
def teacher_lesson_create(request):
    form = LessonForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.created_by = request.user; obj.save(); messages.success(request, "Занятие добавлено."); return redirect("teacher_lessons")
    return _form_page(request, form, "Новое занятие", "Добавить занятие", reverse("teacher_lessons"))


@teacher_required
def teacher_lesson_edit(request, pk):
    obj = get_object_or_404(Lesson, pk=pk); form = LessonForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Занятие сохранено."); return redirect("teacher_lessons")
    return _form_page(request, form, f"Редактировать: {obj.title}", "Сохранить", reverse("teacher_lessons"))


@teacher_required
def teacher_lesson_delete(request, pk):
    return _delete_page(request, get_object_or_404(Lesson, pk=pk), "занятие", reverse("teacher_lessons"))


@teacher_required
def teacher_plans(request):
    student_id = request.GET.get("student", "")
    items = PlanItem.objects.select_related("student")
    if student_id.isdigit(): items = items.filter(student_id=int(student_id))
    return render(request, "cabinet/teacher/plan_list.html", {"items": items, "students": User.objects.filter(role=User.Role.STUDENT).order_by("last_name", "first_name"), "selected_student": student_id})


@teacher_required
def teacher_plan_create(request):
    initial = {"student": int(request.GET["student"])} if request.GET.get("student", "").isdigit() else {}
    form = PlanItemForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.created_by = request.user
        if obj.status == PlanItem.Status.DONE: obj.completed_at = timezone.now()
        obj.save(); messages.success(request, "Задача добавлена."); return redirect("teacher_plans")
    return _form_page(request, form, "Новая задача в плане", "Добавить задачу", reverse("teacher_plans"))


@teacher_required
def teacher_plan_edit(request, pk):
    obj = get_object_or_404(PlanItem, pk=pk); form = PlanItemForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.completed_at = timezone.now() if obj.status == PlanItem.Status.DONE and not obj.completed_at else (None if obj.status != PlanItem.Status.DONE else obj.completed_at)
        obj.save(); messages.success(request, "Задача сохранена."); return redirect("teacher_plans")
    return _form_page(request, form, f"Редактировать: {obj.title}", "Сохранить", reverse("teacher_plans"))


@teacher_required
def teacher_plan_delete(request, pk):
    return _delete_page(request, get_object_or_404(PlanItem, pk=pk), "задачу", reverse("teacher_plans"))


@teacher_required
def teacher_exams(request):
    return render(request, "cabinet/teacher/exam_list.html", {"exams": Exam.objects.prefetch_related("questions")})


@teacher_required
def teacher_exam_detail(request, pk):
    exam = get_object_or_404(Exam.objects.prefetch_related("questions"), pk=pk)
    return render(request, "cabinet/teacher/exam_detail.html", {"exam": exam, "attempts": exam.attempts.filter(finished_at__isnull=False).select_related("student")})


@teacher_required
def teacher_exam_create(request):
    form = ExamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.created_by = request.user; obj.save(); messages.success(request, "Пробник создан. Добавьте задания."); return redirect("teacher_exam_detail", pk=obj.pk)
    return _form_page(request, form, "Новый пробник", "Создать пробник", reverse("teacher_exams"))


@teacher_required
def teacher_exam_edit(request, pk):
    obj = get_object_or_404(Exam, pk=pk); form = ExamForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Пробник сохранён."); return redirect("teacher_exam_detail", pk=pk)
    return _form_page(request, form, f"Редактировать: {obj.title}", "Сохранить", reverse("teacher_exam_detail", args=[pk]))


@teacher_required
def teacher_exam_delete(request, pk):
    return _delete_page(request, get_object_or_404(Exam, pk=pk), "пробник и все результаты", reverse("teacher_exams"))


@teacher_required
def teacher_question_create(request, exam_pk):
    exam = get_object_or_404(Exam, pk=exam_pk)
    next_order = (exam.questions.aggregate(max_order=Max("order"))["max_order"] or 0) + 1
    form = ExamQuestionForm(request.POST or None, initial={"order": next_order})
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False); obj.exam = exam; obj.save(); messages.success(request, "Задание добавлено."); return redirect("teacher_exam_detail", pk=exam.pk)
    return _form_page(request, form, f"Новое задание: {exam.title}", "Добавить задание", reverse("teacher_exam_detail", args=[exam.pk]))


@teacher_required
def teacher_question_edit(request, pk):
    obj = get_object_or_404(ExamQuestion.objects.select_related("exam"), pk=pk); form = ExamQuestionForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Задание сохранено."); return redirect("teacher_exam_detail", pk=obj.exam_id)
    return _form_page(request, form, f"Редактировать задание {obj.order}", "Сохранить", reverse("teacher_exam_detail", args=[obj.exam_id]))


@teacher_required
def teacher_question_delete(request, pk):
    obj = get_object_or_404(ExamQuestion.objects.select_related("exam"), pk=pk)
    return _delete_page(request, obj, "задание", reverse("teacher_exam_detail", args=[obj.exam_id]))


def _form_page(request, form, title, submit, cancel, note=""):
    return render(request, "cabinet/teacher/form.html", {"form": form, "page_title": title, "submit_text": submit, "cancel_url": cancel, "form_note": note})


def _delete_page(request, obj, label, cancel):
    if request.method == "POST":
        obj.delete(); messages.success(request, "Объект удалён."); return redirect(cancel)
    return render(request, "cabinet/teacher/confirm_delete.html", {"object": obj, "object_label": label, "cancel_url": cancel})
