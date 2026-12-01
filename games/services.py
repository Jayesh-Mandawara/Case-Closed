import base64
import io
import logging
import os

import qrcode
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.http import HttpRequest
from django.urls import reverse

from .models import GameParticipant, GameRoom, ScoreEvent, Team

logger = logging.getLogger(__name__)


def broadcast_room_event(room_code: str, event_type: str, payload: dict | None = None) -> None:
    """Safely send a real-time event to all clients in a room's channel group."""
    channel_layer = get_channel_layer()
    if not channel_layer:
        return
    data = {"type": event_type, **(payload or {})}
    try:
        async_to_sync(channel_layer.group_send)(
            f"game_{room_code}",
            {"type": "game_event", "data": data},
        )
    except Exception as exc:
        logger.warning("Channel broadcast failed for room %s: %s", room_code, exc)


def award_points(participant: GameParticipant, reason: str, points: int) -> int:
    """Server-authoritative score update with audit trail and live broadcast."""
    with transaction.atomic():
        GameParticipant.objects.filter(pk=participant.pk).update(score=F("score") + points)
        participant.refresh_from_db(fields=["score"])
        ScoreEvent.objects.create(
            participant=participant,
            room=participant.room,
            reason=reason,
            points=points,
        )
    broadcast_room_event(
        participant.room.room_code,
        "leaderboard_updated",
        {
            "participant_id": participant.id,
            "nickname": participant.nickname,
            "score": participant.score,
            "reason": reason,
            "points": points,
        },
    )
    return participant.score


def generate_room_qr(room_code: str, join_url: str) -> str:
    """Generate a QR PNG (saved to media/qr and returned as a base64 data URI)."""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(join_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0B0F19", back_color="#FFFFFF")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    png_bytes = buffer.getvalue()

    qr_dir = os.path.join(settings.MEDIA_ROOT, "qr")
    os.makedirs(qr_dir, exist_ok=True)
    with open(os.path.join(qr_dir, f"{room_code}.png"), "wb") as f:
        f.write(png_bytes)

    encoded = base64.b64encode(png_bytes).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def build_room_join_url(request: HttpRequest, room_code: str) -> str:
    path = reverse("join_room_code", args=[room_code])
    if settings.PUBLIC_BASE_URL:
        return f"{settings.PUBLIC_BASE_URL}{path}"
    return request.build_absolute_uri(path)


def get_leaderboard_data(room: GameRoom) -> dict:
    """Return individual and team standings without leaking hidden case facts."""
    participants = (
        room.participants.select_related("team", "user")
        .order_by("-score", "joined_at")
    )
    individual_rows = [
        {
            "id": p.id,
            "nickname": p.nickname,
            "username": p.user.username,
            "team": p.team.name if p.team else None,
            "score": p.score,
            "rank": idx + 1,
        }
        for idx, p in enumerate(participants)
    ]

    team_rows = []
    if room.mode == "TEAM":
        teams = Team.objects.filter(room=room).prefetch_related("members")
        computed = [
            {
                "id": t.id,
                "name": t.name,
                "member_count": t.members.count(),
                "members": [m.nickname for m in t.members.all()],
                "score": sum(m.score for m in t.members.all()),
            }
            for t in teams
        ]
        computed.sort(key=lambda r: (-r["score"], r["name"]))
        for idx, row in enumerate(computed):
            row["rank"] = idx + 1
        team_rows = computed

    return {
        "individuals": individual_rows,
        "teams": team_rows,
    }
