from django.db import models


class CrimeCase(models.Model):
    DIFFICULTY = [
        ("EASY", "Easy"),
        ("MEDIUM", "Medium"),
        ("HARD", "Hard"),
    ]
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    location = models.CharField(max_length=200)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY, default="MEDIUM")
    victim_name = models.CharField(max_length=100)
    incident_time = models.CharField(max_length=100)
    # Secret solution fields - NEVER expose to students before host reveal
    solution = models.TextField()
    motive = models.TextField()
    correct_weapon = models.CharField(max_length=150)
    weapon_choices = models.JSONField(default=list, blank=True)
    motive_choices = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Suspect(models.Model):
    case = models.ForeignKey(CrimeCase, related_name="suspects", on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    role_title = models.CharField(max_length=120, blank=True, default="Suspect")
    description = models.TextField()
    alibi = models.TextField()
    # Secret AI-only & reveal-only fields
    hidden_facts = models.JSONField(default=dict)
    personality = models.CharField(max_length=250, help_text="Character tone and speaking style")
    is_culprit = models.BooleanField(default=False)
    elimination_reason = models.TextField(blank=True, default="")
    avatar = models.ImageField(upload_to="suspects/", blank=True)

    def __str__(self):
        return f"{self.name} ({self.case.title})"


class Evidence(models.Model):
    TYPE_CHOICES = [
        ("FORENSIC", "Forensic Report"),
        ("CCTV", "CCTV / Surveillance"),
        ("MESSAGE", "Digital Message"),
        ("FINANCIAL", "Financial Record"),
        ("WITNESS", "Witness Statement"),
        ("PHYSICAL", "Physical Clue"),
    ]
    case = models.ForeignKey(CrimeCase, related_name="evidence", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    evidence_type = models.CharField(max_length=50, choices=TYPE_CHOICES, default="PHYSICAL")
    unlock_order = models.PositiveIntegerField(default=0)
    is_contradiction = models.BooleanField(default=False)
    contradiction_note = models.TextField(blank=True, default="")
    points_value = models.PositiveIntegerField(default=25)
    media = models.FileField(upload_to="evidence/", blank=True)

    class Meta:
        ordering = ["unlock_order", "id"]

    def __str__(self):
        return f"{self.title} ({self.case.title})"


class TimelineEvent(models.Model):
    case = models.ForeignKey(CrimeCase, related_name="timeline", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    event_time = models.CharField(max_length=100)
    description = models.TextField()
    correct_order = models.PositiveIntegerField()

    class Meta:
        ordering = ["correct_order", "id"]

    def __str__(self):
        return f"{self.title} – {self.event_time}"
