import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_room_code():
    return uuid.uuid4().hex[:6].upper()


def generate_join_token():
    return uuid.uuid4().hex


class GameRoom(models.Model):
    MODE_CHOICES = [
        ("INDIVIDUAL", "Individual"),
        ("TEAM", "Team"),
    ]
    STATUS_CHOICES = [
        ("WAITING", "Waiting"),
        ("ACTIVE", "Active"),
        ("PAUSED", "Paused"),
        ("COMPLETED", "Completed"),
    ]

    room_code = models.CharField(
        max_length=8, unique=True, default=generate_room_code, db_index=True
    )
    case = models.ForeignKey("cases.CrimeCase", on_delete=models.PROTECT)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    mode = models.CharField(max_length=15, choices=MODE_CHOICES, default="INDIVIDUAL")
    status = models.CharField(
        max_length=15, choices=STATUS_CHOICES, default="WAITING", db_index=True
    )
    duration_minutes = models.PositiveIntegerField(default=25)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    unlocked_clue_level = models.PositiveIntegerField(default=1)
    is_revealed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def seconds_remaining(self) -> int:
        if not self.started_at:
            return self.duration_minutes * 60
        end_ref = self.ended_at or timezone.now()
        elapsed = (end_ref - self.started_at).total_seconds()
        remaining = int(self.duration_minutes * 60 - elapsed)
        return max(0, remaining)

    def __str__(self):
        return f"{self.room_code} – {self.case.title}"


class Team(models.Model):
    room = models.ForeignKey(GameRoom, related_name="teams", on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["room", "name"], name="unique_team_name_in_room")
        ]

    @property
    def total_score(self) -> int:
        return sum(member.score for member in self.members.all())

    def __str__(self):
        return f"{self.name} ({self.room.room_code})"


class GameParticipant(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    room = models.ForeignKey(
        GameRoom, related_name="participants", on_delete=models.CASCADE, db_index=True
    )
    team = models.ForeignKey(
        Team, related_name="members", null=True, blank=True, on_delete=models.SET_NULL
    )
    nickname = models.CharField(max_length=50)
    score = models.IntegerField(default=0)
    join_token = models.CharField(max_length=32, unique=True, default=generate_join_token)
    joined_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "room"], name="unique_user_per_room")
        ]

    def __str__(self):
        return f"{self.nickname} – {self.room.room_code}"


class ScoreEvent(models.Model):
    participant = models.ForeignKey(
        GameParticipant, related_name="score_events", on_delete=models.CASCADE
    )
    room = models.ForeignKey(GameRoom, related_name="score_events", on_delete=models.CASCADE)
    reason = models.CharField(max_length=200)
    points = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.participant.nickname}: {self.points:+d} ({self.reason})"
