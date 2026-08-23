from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from cabinet.models import Exam, ExamAnswer, ExamAttempt, ExamQuestion, Lecture, Lesson, PlanItem, User


class Command(BaseCommand):
    help = "Создаёт демоданные для локального знакомства с проектом."

    def handle(self, *args, **options):
        teacher, _ = User.objects.get_or_create(username="teacher")
        teacher.role, teacher.is_staff, teacher.is_superuser = User.Role.TEACHER, True, True
        teacher.first_name, teacher.last_name = "Анна", "Преподаватель"
        teacher.set_password("Teacher123!"); teacher.save()

        students = []
        for username, first, last, target, universities in [
            ("ivanov", "Иван", "Иванов", 85, "ИТМО\nВШЭ"),
            ("petrova", "Мария", "Петрова", 90, "МГУ\nМФТИ"),
        ]:
            user, _ = User.objects.get_or_create(username=username)
            user.role, user.first_name, user.last_name = User.Role.STUDENT, first, last
            user.target_score, user.desired_universities, user.is_active = target, universities, True
            user.set_password("Student123!"); user.save(); students.append(user)

        today = timezone.localdate()
        Lecture.objects.update_or_create(title="Системы счисления", defaults={"summary":"Перевод чисел и арифметика в разных основаниях.","content":"1. Позиционные системы счисления.\n2. Перевод из десятичной системы.\n3. Перевод в десятичную систему.\n4. Типовые задачи ЕГЭ и частые ошибки.","lesson_date":today-timedelta(days=14),"is_published":True,"author":teacher})
        Lecture.objects.update_or_create(title="Логика и таблицы истинности", defaults={"summary":"Логические операции, преобразования и анализ выражений.","content":"Конъюнкция, дизъюнкция, отрицание и импликация.\n\nАлгоритм построения таблицы истинности и способы сократить перебор.","lesson_date":today-timedelta(days=7),"is_published":True,"author":teacher})
        now = timezone.now()
        Lesson.objects.update_or_create(title="Разбор задания 14", defaults={"starts_at":now+timedelta(days=3),"duration_minutes":90,"location_or_link":"https://meet.example.com/ege-demo","description":"Системы счисления и способы оптимизации решения.","created_by":teacher})
        Lesson.objects.update_or_create(title="Логические выражения", defaults={"starts_at":now-timedelta(days=7),"duration_minutes":90,"description":"Практика по таблицам истинности.","created_by":teacher})
        PlanItem.objects.update_or_create(student=students[0], title="Решить 10 задач №14", defaults={"description":"Отметить задачи, где возникли ошибки.","due_date":today+timedelta(days=4),"status":PlanItem.Status.IN_PROGRESS,"created_by":teacher})
        PlanItem.objects.update_or_create(student=students[0], title="Повторить логические операции", defaults={"due_date":today+timedelta(days=7),"status":PlanItem.Status.PLANNED,"created_by":teacher})

        exam, _ = Exam.objects.update_or_create(title="Диагностический мини-пробник", defaults={"description":"Четыре коротких задания для проверки базовых тем.","instructions":"Вводите только ответ без пояснений.","is_published":True,"time_limit_minutes":30,"max_attempts":5,"created_by":teacher})
        specs = [(1,"Переведите число 1010₂ в десятичную систему.","10","10 в десятичной системе."),(2,"Сколько единиц в двоичной записи числа 15?","4","15 = 1111₂."),(3,"Чему равно 2⁵?","32","2⁵ = 32."),(4,"Сколько бит в одном байте?","8","В одном байте 8 бит.")]
        questions = []
        for order, text, answer, explanation in specs:
            q, _ = ExamQuestion.objects.update_or_create(exam=exam, order=order, defaults={"text":text,"correct_answer":answer,"points":1,"explanation":explanation})
            questions.append(q)
        ExamAttempt.objects.filter(exam=exam, student=students[0]).delete()
        for days, correct_count in [(40,2),(20,3),(4,4)]:
            finished = now-timedelta(days=days)
            attempt = ExamAttempt.objects.create(exam=exam, student=students[0], finished_at=finished, earned_points=Decimal(correct_count), max_points=Decimal(4), score=correct_count*25)
            ExamAttempt.objects.filter(pk=attempt.pk).update(started_at=finished-timedelta(minutes=25))
            for index, question in enumerate(questions):
                correct = index < correct_count
                ExamAnswer.objects.create(attempt=attempt, question=question, answer=question.correct_answer if correct else "0", is_correct=correct, earned_points=1 if correct else 0)
        self.stdout.write(self.style.SUCCESS("Демоданные готовы: teacher / Teacher123!, ivanov / Student123!."))
