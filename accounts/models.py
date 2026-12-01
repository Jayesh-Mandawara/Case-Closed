from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ("HOST", "Managed Host"),
        ("STUDENT", "Student Detective"),
        ("PERSONAL", "Personal Detective"),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="PERSONAL")
    avatar = models.CharField(max_length=100, blank=True, default="detective")
    total_xp = models.PositiveIntegerField(default=0)

    @property
    def can_host_rooms(self) -> bool:
        return self.is_staff or self.role in {"HOST", "PERSONAL"}

    @property
    def detective_rank(self) -> str:
        xp = self.total_xp
        if xp >= 1000:
            return "Master Sleuth"
        if xp >= 600:
            return "Chief Investigator"
        if xp >= 300:
            return "Senior Inspector"
        if xp >= 100:
            return "Field Detective"
        return "Rookie Investigator"

    def __str__(self):
        return f"{self.username} ({self.role})"
