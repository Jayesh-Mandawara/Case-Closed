from django.contrib import admin
from .models import GameRoom, Team, GameParticipant

@admin.register(GameRoom)
class GameRoomAdmin(admin.ModelAdmin):
    list_display = ("room_code", "case", "host", "mode", "status", "created_at")
    list_filter = ("mode", "status", "case")
    search_fields = ("room_code", "host__username")

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "room")
    list_filter = ("room",)
    search_fields = ("name",)

@admin.register(GameParticipant)
class GameParticipantAdmin(admin.ModelAdmin):
    list_display = ("nickname", "user", "room", "team", "score")
    list_filter = ("room", "team")
    search_fields = ("nickname", "user__username")
