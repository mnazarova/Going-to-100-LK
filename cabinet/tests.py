from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Exam, ExamQuestion, Lecture, User


class CabinetTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="teacher", password="Teacher123!", role=User.Role.TEACHER, is_staff=True)
        self.student = User.objects.create_user(username="student", password="Student123!", role=User.Role.STUDENT)

    def test_public_registration_is_absent(self):
        self.assertEqual(self.client.get("/accounts/register/").status_code, 404)

    def test_password_is_hashed(self):
        self.assertNotEqual(self.student.password, "Student123!")
        self.assertTrue(self.student.check_password("Student123!"))

    def test_student_cannot_open_teacher_section(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("teacher_students")).status_code, 403)

    def test_teacher_can_open_teacher_section(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("teacher_students")).status_code, 200)

    def test_unpublished_lecture_hidden_from_student(self):
        lecture = Lecture.objects.create(title="Черновик", content="Текст", author=self.teacher, is_published=False)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("lecture_detail", args=[lecture.pk])).status_code, 404)

    def test_exam_is_scored(self):
        exam = Exam.objects.create(title="Тест", is_published=True, max_attempts=1, created_by=self.teacher)
        question = ExamQuestion.objects.create(exam=exam, order=1, text="6 * 7", correct_answer="42", points=1)
        self.client.force_login(self.student)
        response = self.client.post(reverse("exam_take", args=[exam.pk]), {f"question_{question.pk}": "42"})
        self.assertEqual(response.status_code, 302)
        attempt = self.student.exam_attempts.get(exam=exam)
        self.assertEqual(attempt.score, 100)
        self.assertIsNotNone(attempt.finished_at)

    def test_teacher_can_create_student_account(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("teacher_student_create"), {
            "username": "new_student", "first_name": "Новый", "last_name": "Ученик",
            "target_score": 80, "desired_universities": "ИТМО", "birth_date": "2009-01-01",
            "password1": "StrongPass-2026!", "password2": "StrongPass-2026!",
        })
        self.assertEqual(response.status_code, 302)
        created = User.objects.get(username="new_student")
        self.assertEqual(created.role, User.Role.STUDENT)
        self.assertTrue(created.check_password("StrongPass-2026!"))
