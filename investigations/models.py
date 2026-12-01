from django.db import models


class SoloInvestigation(models.Model):
    user = models.ForeignKey(
        "accounts.User", related_name="solo_investigations", on_delete=models.CASCADE
    )
    case = models.ForeignKey(
        "cases.CrimeCase", related_name="solo_investigations", on_delete=models.CASCADE
    )
    accused_suspect = models.ForeignKey(
        "cases.Suspect", null=True, blank=True, on_delete=models.SET_NULL
    )
    weapon = models.CharField(max_length=150, blank=True)
    motive = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    score = models.PositiveIntegerField(default=0)
    is_solved = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "case"], name="unique_solo_investigation_per_case"
            )
        ]

    def __str__(self):
        return f"{self.user.username} · {self.case.title}"


class EvidenceDiscovery(models.Model):
    participant = models.ForeignKey(
        "games.GameParticipant", related_name="discoveries", on_delete=models.CASCADE
    )
    evidence = models.ForeignKey("cases.Evidence", on_delete=models.CASCADE)
    flagged_contradiction = models.BooleanField(default=False)
    discovered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "evidence"], name="unique_evidence_discovery"
            )
        ]
        indexes = [models.Index(fields=["participant", "evidence"])]

    def __str__(self):
        return f"{self.participant.nickname} discovered {self.evidence.title}"


class TimelineSubmission(models.Model):
    participant = models.ForeignKey(
        "games.GameParticipant", related_name="timeline_submissions", on_delete=models.CASCADE
    )
    room = models.ForeignKey("games.GameRoom", on_delete=models.CASCADE)
    ordered_event_ids = models.JSONField(default=list)
    correct_count = models.PositiveIntegerField(default=0)
    total_count = models.PositiveIntegerField(default=0)
    points_earned = models.IntegerField(default=0)
    attempts = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "room"], name="unique_timeline_per_participant_room"
            )
        ]

    def __str__(self):
        return f"{self.participant.nickname} timeline ({self.correct_count}/{self.total_count})"


class Accusation(models.Model):
    participant = models.ForeignKey(
        "games.GameParticipant", related_name="accusations", on_delete=models.CASCADE
    )
    room = models.ForeignKey("games.GameRoom", related_name="accusations", on_delete=models.CASCADE)
    suspect = models.ForeignKey("cases.Suspect", on_delete=models.PROTECT)
    weapon = models.CharField(max_length=150)
    motive = models.TextField()
    explanation = models.TextField()
    is_correct_culprit = models.BooleanField(default=False)
    points_earned = models.IntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "room"], name="unique_accusation_per_participant_room"
            )
        ]

    def __str__(self):
        return f"{self.participant.nickname} → {self.suspect.name}"
