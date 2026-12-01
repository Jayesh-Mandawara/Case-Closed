from django.contrib import admin
from .models import EvidenceDiscovery, TimelineSubmission, Accusation


@admin.register(EvidenceDiscovery)
class EvidenceDiscoveryAdmin(admin.ModelAdmin):
    list_display = ("participant", "evidence", "flagged_contradiction", "discovered_at")
    list_filter = ("flagged_contradiction",)


@admin.register(TimelineSubmission)
class TimelineSubmissionAdmin(admin.ModelAdmin):
    list_display = ("participant", "room", "correct_count", "total_count", "points_earned", "attempts")


@admin.register(Accusation)
class AccusationAdmin(admin.ModelAdmin):
    list_display = ("participant", "room", "suspect", "weapon", "is_correct_culprit", "points_earned", "submitted_at")
    list_filter = ("is_correct_culprit", "room")
