from django.contrib import admin
from .models import Interrogation, InterrogationMessage


@admin.register(Interrogation)
class InterrogationAdmin(admin.ModelAdmin):
    list_display = ("participant", "suspect", "room", "created_at")
    list_filter = ("room", "suspect")


@admin.register(InterrogationMessage)
class InterrogationMessageAdmin(admin.ModelAdmin):
    list_display = ("interrogation", "sender", "created_at")
    list_filter = ("sender",)
