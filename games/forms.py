from django import forms
from cases.models import CrimeCase
from .models import GameRoom


class CreateRoomForm(forms.Form):
    case = forms.ModelChoiceField(
        queryset=CrimeCase.objects.filter(is_published=True).order_by("title"),
        label="Select Mystery Case",
        empty_label=None,
        help_text="Only published mysteries can be hosted.",
    )
    mode = forms.ChoiceField(
        choices=GameRoom.MODE_CHOICES,
        label="Player Mode",
        help_text="Choose individual scores or shared team standings.",
    )
    duration_minutes = forms.IntegerField(
        min_value=5,
        max_value=120,
        initial=25,
        label="Investigation Timer (minutes)",
        help_text="Set a timer from 5 to 120 minutes.",
    )


class JoinRoomForm(forms.Form):
    room_code = forms.CharField(
        max_length=8,
        label="Room Code",
        widget=forms.TextInput(attrs={"placeholder": "e.g. A1B2C3", "style": "text-transform: uppercase;"}),
    )
    nickname = forms.CharField(
        max_length=50,
        label="Detective Name",
        widget=forms.TextInput(attrs={"placeholder": "Agent Vikram / Team Alpha"}),
    )
    team_name = forms.CharField(
        max_length=100,
        required=False,
        label="Team Name (if Team Mode)",
        widget=forms.TextInput(attrs={"placeholder": "Leave blank in Individual mode or pick/create team"}),
    )
