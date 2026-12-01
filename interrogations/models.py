from django.db import models


class Interrogation(models.Model):
    participant = models.ForeignKey(
        "games.GameParticipant", related_name="interrogations", on_delete=models.CASCADE
    )
    suspect = models.ForeignKey("cases.Suspect", on_delete=models.CASCADE)
    room = models.ForeignKey("games.GameRoom", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "suspect", "room"],
                name="unique_interrogation_session",
            )
        ]

    def __str__(self):
        return f"{self.participant.nickname} ↔ {self.suspect.name}"


class InterrogationMessage(models.Model):
    SENDER_CHOICES = [
        ("PLAYER", "Player"),
        ("SUSPECT", "Suspect"),
    ]
    interrogation = models.ForeignKey(
        Interrogation, related_name="messages", on_delete=models.CASCADE
    )
    sender = models.CharField(max_length=10, choices=SENDER_CHOICES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.sender}] {self.message[:40]}"
