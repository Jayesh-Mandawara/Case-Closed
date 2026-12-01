from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=[
            ("STUDENT", "Student Detective"),
            ("PERSONAL", "Personal Detective"),
        ],
        required=True,
        help_text="Student accounts can join hosted rooms. Personal accounts can investigate solo and host rooms for friends.",
    )

    class Meta:
        model = User
        fields = ("username", "email", "role", "password1", "password2")
