from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"), path("health/", views.health, name="health"),
    path("dashboard/", views.dashboard, name="dashboard"), path("profile/", views.profile_edit, name="profile_edit"),
    path("lectures/", views.lecture_list, name="lecture_list"), path("lectures/<int:pk>/", views.lecture_detail, name="lecture_detail"),
    path("schedule/", views.schedule_list, name="schedule_list"), path("plan/", views.plan_list, name="plan_list"),
    path("plan/<int:pk>/status/", views.plan_set_status, name="plan_set_status"),
    path("exams/", views.exam_list, name="exam_list"), path("exams/<int:pk>/", views.exam_detail, name="exam_detail"),
    path("exams/<int:pk>/take/", views.exam_take, name="exam_take"), path("attempts/<int:pk>/", views.attempt_result, name="attempt_result"),
    path("teacher/students/", views.teacher_students, name="teacher_students"), path("teacher/students/new/", views.teacher_student_create, name="teacher_student_create"),
    path("teacher/students/<int:pk>/", views.teacher_student_detail, name="teacher_student_detail"), path("teacher/students/<int:pk>/edit/", views.teacher_student_edit, name="teacher_student_edit"),
    path("teacher/students/<int:pk>/password/", views.teacher_student_password, name="teacher_student_password"), path("teacher/students/<int:pk>/toggle-active/", views.teacher_student_toggle_active, name="teacher_student_toggle_active"),
    path("teacher/lectures/", views.teacher_lectures, name="teacher_lectures"), path("teacher/lectures/new/", views.teacher_lecture_create, name="teacher_lecture_create"),
    path("teacher/lectures/<int:pk>/edit/", views.teacher_lecture_edit, name="teacher_lecture_edit"), path("teacher/lectures/<int:pk>/delete/", views.teacher_lecture_delete, name="teacher_lecture_delete"),
    path("teacher/lessons/", views.teacher_lessons, name="teacher_lessons"), path("teacher/lessons/new/", views.teacher_lesson_create, name="teacher_lesson_create"),
    path("teacher/lessons/<int:pk>/edit/", views.teacher_lesson_edit, name="teacher_lesson_edit"), path("teacher/lessons/<int:pk>/delete/", views.teacher_lesson_delete, name="teacher_lesson_delete"),
    path("teacher/plans/", views.teacher_plans, name="teacher_plans"), path("teacher/plans/new/", views.teacher_plan_create, name="teacher_plan_create"),
    path("teacher/plans/<int:pk>/edit/", views.teacher_plan_edit, name="teacher_plan_edit"), path("teacher/plans/<int:pk>/delete/", views.teacher_plan_delete, name="teacher_plan_delete"),
    path("teacher/exams/", views.teacher_exams, name="teacher_exams"), path("teacher/exams/new/", views.teacher_exam_create, name="teacher_exam_create"),
    path("teacher/exams/<int:pk>/", views.teacher_exam_detail, name="teacher_exam_detail"), path("teacher/exams/<int:pk>/edit/", views.teacher_exam_edit, name="teacher_exam_edit"),
    path("teacher/exams/<int:pk>/delete/", views.teacher_exam_delete, name="teacher_exam_delete"), path("teacher/exams/<int:exam_pk>/questions/new/", views.teacher_question_create, name="teacher_question_create"),
    path("teacher/questions/<int:pk>/edit/", views.teacher_question_edit, name="teacher_question_edit"), path("teacher/questions/<int:pk>/delete/", views.teacher_question_delete, name="teacher_question_delete"),
]
