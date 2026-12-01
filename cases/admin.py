from django.contrib import admin
from .models import CrimeCase, Suspect, Evidence, TimelineEvent

@admin.register(CrimeCase)
class CrimeCaseAdmin(admin.ModelAdmin):
    list_display = ("title", "difficulty", "is_published", "created_at")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "victim_name")
    list_filter = ("difficulty", "is_published")

@admin.register(Suspect)
class SuspectAdmin(admin.ModelAdmin):
    list_display = ("name", "case", "alibi")
    search_fields = ("name", "case__title")
    list_filter = ("case",)

@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ("title", "case", "evidence_type", "unlock_order")
    list_filter = ("case", "evidence_type")
    search_fields = ("title", "case__title")

@admin.register(TimelineEvent)
class TimelineEventAdmin(admin.ModelAdmin):
    list_display = ("title", "case", "event_time", "correct_order")
    list_filter = ("case",)
    search_fields = ("title", "case__title")
