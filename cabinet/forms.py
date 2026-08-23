from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import Exam, ExamQuestion, Lecture, Lesson, PlanItem, User


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", "form-control")


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["last_name", "first_name", "target_score", "desired_universities", "birth_date"]
        labels = {"last_name": "Фамилия", "first_name": "Имя"}
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),
            "desired_universities": forms.Textarea(attrs={"rows": 4, "placeholder": "Например: ИТМО, ВШЭ, СПбГУ"}),
            "target_score": forms.NumberInput(attrs={"min": 0, "max": 100, "placeholder": "Например, 85"}),
        }


class StudentCreateForm(StyledFormMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "last_name", "first_name", "target_score", "desired_universities", "birth_date")
        labels = {"username": "Логин", "last_name": "Фамилия", "first_name": "Имя"}
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"}), "desired_universities": forms.Textarea(attrs={"rows": 3})}

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user


class StudentEditForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "last_name", "first_name", "target_score", "desired_universities", "birth_date")
        labels = {"username": "Логин", "last_name": "Фамилия", "first_name": "Имя"}
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"}), "desired_universities": forms.Textarea(attrs={"rows": 3})}


class StudentPasswordResetForm(StyledFormMixin, forms.Form):
    password1 = forms.CharField(label="Новый пароль", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Повторите пароль", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password2(self):
        p1, p2 = self.cleaned_data.get("password1"), self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise ValidationError("Пароли не совпадают.")
        if p2:
            password_validation.validate_password(p2, self.user)
        return p2

    def save(self):
        self.user.set_password(self.cleaned_data["password2"])
        self.user.save(update_fields=["password"])
        return self.user


class LectureForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Lecture
        fields = ["title", "summary", "content", "lesson_date", "material_url", "is_published"]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 3}),
            "content": forms.Textarea(attrs={"rows": 16}),
            "lesson_date": forms.DateInput(attrs={"type": "date"}),
            "material_url": forms.URLInput(attrs={"placeholder": "https://... (необязательно)"}),
        }


class LessonForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ["title", "starts_at", "duration_minutes", "location_or_link", "description", "is_cancelled"]
        widgets = {
            "starts_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "description": forms.Textarea(attrs={"rows": 4}),
            "location_or_link": forms.TextInput(attrs={"placeholder": "Кабинет, Zoom/Meet-ссылка или адрес"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["starts_at"].input_formats = ["%Y-%m-%dT%H:%M"]


class PlanItemForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = PlanItem
        fields = ["student", "title", "description", "due_date", "status"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4}), "due_date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = User.objects.filter(role=User.Role.STUDENT).order_by("last_name", "first_name", "username")


class ExamForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Exam
        fields = ["title", "description", "instructions", "available_from", "available_until", "time_limit_minutes", "max_attempts", "is_published"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "instructions": forms.Textarea(attrs={"rows": 5}),
            "available_from": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "available_until": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("available_from", "available_until"):
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean(self):
        cleaned = super().clean()
        starts, ends = cleaned.get("available_from"), cleaned.get("available_until")
        if starts and ends and ends <= starts:
            self.add_error("available_until", "Дата окончания должна быть позже даты начала.")
        return cleaned


class ExamQuestionForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ExamQuestion
        fields = ["order", "text", "correct_answer", "accepted_answers", "points", "explanation", "case_sensitive", "ignore_spaces"]
        widgets = {
            "text": forms.Textarea(attrs={"rows": 7}),
            "accepted_answers": forms.Textarea(attrs={"rows": 3}),
            "explanation": forms.Textarea(attrs={"rows": 5}),
        }


class ExamTakeForm(StyledFormMixin, forms.Form):
    def __init__(self, *args, exam, **kwargs):
        self.exam = exam
        super().__init__(*args, **kwargs)
        for question in exam.questions.all():
            self.fields[f"question_{question.pk}"] = forms.CharField(
                label=f"Ответ на задание {question.order}", required=False, max_length=1000,
                widget=forms.TextInput(attrs={"autocomplete": "off", "placeholder": "Введите ответ"}),
            )
