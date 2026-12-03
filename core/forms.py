from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth import get_user_model

from .course_catalog import active_courses
from .models import Course, StudentRequest, TeacherRequest


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта", max_length=254)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин"
        for name, field in self.fields.items():
            field.widget.attrs.update({"class": "form-control", "aria-describedby": f"id_{name}_errors"})
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["username"].widget.attrs["autocomplete"] = "username"


class LoginForm(AuthenticationForm):
    error_messages = {"invalid_login": "Неверный логин или пароль.", "inactive": "Учётная запись отключена."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин"
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class RequestReviewForm(forms.ModelForm):
    class Meta:
        model = StudentRequest
        fields = ("review_status", "staff_reply")
        widgets = {
            "review_status": forms.Select(attrs={"class": "form-select"}),
            "staff_reply": forms.Textarea(attrs={"class": "form-control", "rows": 4, "maxlength": 2000}),
        }

    def clean(self):
        data = super().clean()
        reply = data.get("staff_reply", "").strip()
        data["staff_reply"] = reply
        if data.get("review_status") == StudentRequest.ReviewStatus.REVIEWED and not reply:
            self.add_error("staff_reply", "Для рассмотренной заявки укажите ответ родителю.")
        return data


class CourseChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, course):
        return f"{course.name} · {course.min_age}–{course.max_age} лет"


class StudentRequestForm(forms.ModelForm):
    parent_email = forms.EmailField(
        label="Электронная почта", max_length=254,
        widget=forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email", "placeholder": "parent@example.com"}),
    )
    child_age = forms.IntegerField(
        label="Возраст ребёнка", min_value=0, max_value=120,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Полных лет"}),
    )
    course = CourseChoiceField(
        label="Курс", queryset=Course.objects.none(), empty_label="Выберите направление",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = StudentRequest
        fields = ("child_full_name", "child_age", "parent_full_name", "parent_phone", "parent_email", "course", "comment")
        labels = {
            "child_full_name": "ФИО ребёнка", "parent_full_name": "ФИО родителя",
            "parent_phone": "Телефон родителя", "parent_email": "Электронная почта",
        }
        widgets = {
            "comment": forms.Textarea(attrs={"class": "form-control", "rows": 3, "maxlength": 500, "placeholder": "Например, удобное время занятий"}),
            "child_full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Фамилия Имя Отчество"}),
            "parent_full_name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "name", "placeholder": "Фамилия Имя Отчество"}),
            "parent_phone": forms.TextInput(attrs={"class": "form-control", "type": "tel", "autocomplete": "tel", "placeholder": "+7 (900) 123-45-67"}),
            "parent_email": forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email", "placeholder": "parent@example.com"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["course"].queryset = active_courses().order_by("min_age", "pk")
        for name, field in self.fields.items():
            field.widget.attrs["aria-describedby"] = f"id_{name}_errors"

    def clean_comment(self):
        return self.cleaned_data.get("comment", "").strip() or "Не указан"

    def clean_parent_phone(self):
        phone = self.cleaned_data["parent_phone"]
        if not 10 <= len("".join(c for c in phone if c.isdigit())) <= 15:
            raise forms.ValidationError("Укажите телефон, содержащий от 10 до 15 цифр.")
        return phone


class TeacherRequestForm(forms.ModelForm):
    experience = forms.IntegerField(
        label="Педагогический стаж, лет",
        min_value=0,
        max_value=70,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Например, 4"}),
    )

    class Meta:
        model = TeacherRequest
        fields = ("full_name", "organization", "email", "experience", "program")
        labels = {
            "full_name": "ФИО педагога",
            "organization": "Организация дополнительного образования",
            "email": "Рабочая почта",
            "program": "Программа поддержки",
        }
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "name"}),
            "organization": forms.TextInput(attrs={"class": "form-control", "autocomplete": "organization"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email"}),
            "program": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        program = self.fields["program"]
        program.queryset = program.queryset.order_by("min_experience", "name")
        program.empty_label = "Выберите программу"
