from django import forms
from .models import CrimeCase, Suspect, Evidence, TimelineEvent


class CrimeCaseForm(forms.ModelForm):
    weapons_csv = forms.CharField(
        required=False,
        label="Weapon Choices (comma-separated)",
        help_text="Options shown to students on the accusation screen (include the correct weapon).",
        widget=forms.TextInput(attrs={"placeholder": "Heavy Brass Candlestick, Letter Opener, Poison"}),
    )
    motives_csv = forms.CharField(
        required=False,
        label="Motive Choices (comma-separated)",
        help_text="Possible motives shown to students (include the true motive).",
        widget=forms.TextInput(attrs={"placeholder": "Embezzlement cover-up, Inheritance dispute, Revenge"}),
    )

    class Meta:
        model = CrimeCase
        fields = (
            "title",
            "slug",
            "difficulty",
            "victim_name",
            "location",
            "incident_time",
            "description",
            "correct_weapon",
            "motive",
            "solution",
            "is_published",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "motive": forms.Textarea(attrs={"rows": 2}),
            "solution": forms.Textarea(attrs={"rows": 4}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        w_csv = self.cleaned_data.get("weapons_csv", "").strip()
        m_csv = self.cleaned_data.get("motives_csv", "").strip()
        if w_csv:
            instance.weapon_choices = [x.strip() for x in w_csv.split(",") if x.strip()]
        elif not instance.weapon_choices and instance.correct_weapon:
            instance.weapon_choices = [instance.correct_weapon]
        if m_csv:
            instance.motive_choices = [x.strip() for x in m_csv.split(",") if x.strip()]
        elif not instance.motive_choices and instance.motive:
            instance.motive_choices = [instance.motive]
        if commit:
            instance.save()
        return instance


class SuspectForm(forms.ModelForm):
    secret_note = forms.CharField(
        required=False,
        label="Hidden AI Knowledge (secret)",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Facts only this suspect knows during AI interrogation."}),
    )

    class Meta:
        model = Suspect
        fields = (
            "name",
            "role_title",
            "description",
            "alibi",
            "personality",
            "is_culprit",
            "elimination_reason",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "alibi": forms.Textarea(attrs={"rows": 2}),
            "elimination_reason": forms.Textarea(attrs={"rows": 2}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        note = self.cleaned_data.get("secret_note", "").strip()
        if note:
            instance.hidden_facts = {"secret": note, "guilty": instance.is_culprit}
        if commit:
            instance.save()
        return instance


class EvidenceForm(forms.ModelForm):
    class Meta:
        model = Evidence
        fields = (
            "title",
            "evidence_type",
            "unlock_order",
            "points_value",
            "description",
            "is_contradiction",
            "contradiction_note",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "contradiction_note": forms.Textarea(attrs={"rows": 2}),
        }


class TimelineEventForm(forms.ModelForm):
    class Meta:
        model = TimelineEvent
        fields = ("correct_order", "event_time", "title", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}
