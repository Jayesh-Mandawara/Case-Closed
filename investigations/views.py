import json
import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from cases.models import CrimeCase, Evidence, Suspect
from games.models import GameParticipant, GameRoom
from games.services import award_points
from .models import Accusation, EvidenceDiscovery, SoloInvestigation, TimelineSubmission


def _require_participant(request, room_code):
    room = get_object_or_404(GameRoom.objects.select_related("case"), room_code=room_code.upper())
    is_host = room.host_id == request.user.id or request.user.is_staff
    participant = GameParticipant.objects.filter(user=request.user, room=room).first()
    return room, participant, is_host


@login_required
def start_solo_case(request, slug):
    case = get_object_or_404(CrimeCase, slug=slug, is_published=True)
    attempt, _ = SoloInvestigation.objects.get_or_create(user=request.user, case=case)
    if attempt.completed_at:
        return redirect("solo_case_result", slug=case.slug)
    return redirect("solo_case_play", slug=case.slug)


@login_required
def solo_case_play(request, slug):
    attempt = get_object_or_404(
        SoloInvestigation.objects.select_related("case"),
        user=request.user,
        case__slug=slug,
        case__is_published=True,
    )
    if attempt.completed_at:
        return redirect("solo_case_result", slug=slug)

    case = attempt.case
    suspects = case.suspects.all().order_by("name")
    evidence = case.evidence.all()
    weapon_choices = case.weapon_choices or [case.correct_weapon]
    motive_choices = case.motive_choices or [case.motive]

    if request.method == "POST":
        suspect = get_object_or_404(
            Suspect, id=request.POST.get("suspect"), case=case
        )
        weapon = request.POST.get("weapon", "").strip()
        motive = request.POST.get("motive", "").strip()
        explanation = request.POST.get("explanation", "").strip()
        if weapon not in weapon_choices or motive not in motive_choices:
            messages.error(request, "Choose a weapon and motive from the case evidence.")
        elif len(explanation) < 20:
            messages.error(request, "Add at least 20 characters explaining your theory.")
        else:
            with transaction.atomic():
                attempt = SoloInvestigation.objects.select_for_update().get(pk=attempt.pk)
                if attempt.completed_at:
                    return redirect("solo_case_result", slug=slug)
                culprit_correct = suspect.is_culprit
                weapon_correct = weapon.casefold() == case.correct_weapon.casefold()
                motive_correct = motive.casefold() == case.motive.casefold()
                score = (
                    (150 if culprit_correct else 0)
                    + (50 if weapon_correct else 0)
                    + (50 if motive_correct else 0)
                )
                attempt.accused_suspect = suspect
                attempt.weapon = weapon
                attempt.motive = motive
                attempt.explanation = explanation
                attempt.score = score
                attempt.is_solved = culprit_correct and weapon_correct and motive_correct
                attempt.completed_at = timezone.now()
                attempt.save(
                    update_fields=[
                        "accused_suspect",
                        "weapon",
                        "motive",
                        "explanation",
                        "score",
                        "is_solved",
                        "completed_at",
                    ]
                )
                if score:
                    User.objects.filter(pk=request.user.pk).update(
                        total_xp=F("total_xp") + score
                    )
            return redirect("solo_case_result", slug=slug)

    return render(
        request,
        "investigation/solo_case.html",
        {
            "attempt": attempt,
            "case": case,
            "suspects": suspects,
            "evidence": evidence,
            "weapon_choices": weapon_choices,
            "motive_choices": motive_choices,
        },
    )


@login_required
def solo_case_result(request, slug):
    attempt = get_object_or_404(
        SoloInvestigation.objects.select_related("case", "accused_suspect"),
        user=request.user,
        case__slug=slug,
        completed_at__isnull=False,
    )
    culprit = attempt.case.suspects.filter(is_culprit=True).first()
    return render(
        request,
        "investigation/solo_result.html",
        {"attempt": attempt, "culprit": culprit},
    )


@login_required
def evidence_locker(request, room_code):
    room, participant, is_host = _require_participant(request, room_code)
    if not participant and not is_host:
        return redirect("join_room_code", room_code=room.room_code)
    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    unlocked_evidence = list(
        room.case.evidence.filter(unlock_order__lte=room.unlocked_clue_level).order_by("unlock_order", "id")
    )
    locked_count = room.case.evidence.filter(unlock_order__gt=room.unlocked_clue_level).count()

    discoveries = {}
    if participant:
        discoveries = {
            d.evidence_id: d
            for d in EvidenceDiscovery.objects.filter(participant=participant)
        }

    evidence_rows = [
        {
            "item": ev,
            "discovery": discoveries.get(ev.id),
        }
        for ev in unlocked_evidence
    ]

    return render(
        request,
        "investigation/evidence_locker.html",
        {
            "room": room,
            "participant": participant,
            "is_host": is_host,
            "evidence_rows": evidence_rows,
            "locked_count": locked_count,
        },
    )


@login_required
@require_POST
def collect_evidence(request, room_code, evidence_id):
    room, participant, is_host = _require_participant(request, room_code)
    if not participant:
        messages.info(request, "Host preview mode does not record student discoveries.")
        return redirect("evidence_locker", room_code=room.room_code)
    if room.status != "ACTIVE":
        messages.warning(request, "Game is currently paused or completed.")
        return redirect("evidence_locker", room_code=room.room_code)

    evidence = get_object_or_404(
        Evidence,
        id=evidence_id,
        case=room.case,
        unlock_order__lte=room.unlocked_clue_level,
    )
    discovery, created = EvidenceDiscovery.objects.get_or_create(
        participant=participant,
        evidence=evidence,
    )
    if created:
        award_points(participant, f"Collected clue: {evidence.title}", evidence.points_value)
        messages.success(request, f"Logged '{evidence.title}' (+{evidence.points_value} pts)!")
    else:
        messages.info(request, f"'{evidence.title}' is already in your locker.")
    return redirect("evidence_locker", room_code=room.room_code)


@login_required
@require_POST
def flag_contradiction(request, room_code, evidence_id):
    room, participant, is_host = _require_participant(request, room_code)
    if not participant:
        return redirect("evidence_locker", room_code=room.room_code)
    if room.status != "ACTIVE":
        messages.warning(request, "Game is currently paused or completed.")
        return redirect("evidence_locker", room_code=room.room_code)

    evidence = get_object_or_404(
        Evidence,
        id=evidence_id,
        case=room.case,
        unlock_order__lte=room.unlocked_clue_level,
    )
    discovery, created = EvidenceDiscovery.objects.get_or_create(
        participant=participant,
        evidence=evidence,
    )
    if created:
        award_points(participant, f"Collected clue: {evidence.title}", evidence.points_value)

    if discovery.flagged_contradiction:
        messages.info(request, "You already analyzed this clue for contradictions.")
        return redirect("evidence_locker", room_code=room.room_code)

    discovery.flagged_contradiction = True
    discovery.save(update_fields=["flagged_contradiction"])

    if evidence.is_contradiction:
        award_points(participant, f"Spotted contradiction in {evidence.title}", 20)
        messages.success(request, f"Sharp eye! Contradiction confirmed (+20 pts): {evidence.contradiction_note}")
    else:
        award_points(participant, f"False contradiction flag on {evidence.title}", -5)
        messages.warning(request, "No alibi contradiction found in this item (-5 pts penalty).")

    return redirect("evidence_locker", room_code=room.room_code)


@login_required
def timeline_puzzle(request, room_code):
    room, participant, is_host = _require_participant(request, room_code)
    if not participant and not is_host:
        return redirect("join_room_code", room_code=room.room_code)
    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    events = list(room.case.timeline.all().order_by("correct_order"))
    existing = (
        TimelineSubmission.objects.filter(participant=participant, room=room).first()
        if participant
        else None
    )

    if request.method == "POST":
        if not participant:
            messages.info(request, "Host preview cannot submit timeline scores.")
            return redirect("timeline_puzzle", room_code=room.room_code)
        if room.status != "ACTIVE":
            messages.warning(request, "Game is paused or completed.")
            return redirect("timeline_puzzle", room_code=room.room_code)

        raw_order = request.POST.get("ordered_ids", "")
        try:
            submitted_ids = [int(x) for x in raw_order.split(",") if x.strip()]
        except ValueError:
            messages.error(request, "Invalid timeline order submitted.")
            return redirect("timeline_puzzle", room_code=room.room_code)

        expected_ids = [e.id for e in events]
        if set(submitted_ids) != set(expected_ids) or len(submitted_ids) != len(expected_ids):
            messages.error(request, "Please include every timeline event exactly once.")
            return redirect("timeline_puzzle", room_code=room.room_code)

        correct_count = sum(1 for a, b in zip(submitted_ids, expected_ids) if a == b)
        total_count = len(expected_ids)
        base_points = correct_count * 15 + (20 if correct_count == total_count else 0)

        if existing:
            new_attempts = existing.attempts + 1
            best_points = max(0, base_points - 5 * (new_attempts - 1))
            delta = max(0, best_points - existing.points_earned)
            existing.ordered_event_ids = submitted_ids
            existing.correct_count = correct_count
            existing.total_count = total_count
            existing.attempts = new_attempts
            existing.points_earned += delta
            existing.save()
        else:
            delta = base_points
            existing = TimelineSubmission.objects.create(
                participant=participant,
                room=room,
                ordered_event_ids=submitted_ids,
                correct_count=correct_count,
                total_count=total_count,
                points_earned=delta,
                attempts=1,
            )

        if delta > 0:
            award_points(participant, f"Timeline accuracy ({correct_count}/{total_count})", delta)

        if correct_count == total_count:
            messages.success(request, f"Perfect chronology! {correct_count}/{total_count} events in exact order (+{delta} pts).")
        else:
            messages.info(request, f"{correct_count} of {total_count} events in the right position (+{delta} pts). You can refine and resubmit!")
        return redirect("timeline_puzzle", room_code=room.room_code)

    # Order events for display: use participant's previous order, or deterministic shuffle
    if existing and existing.ordered_event_ids:
        by_id = {e.id: e for e in events}
        ordered_events = [by_id[eid] for eid in existing.ordered_event_ids if eid in by_id]
    else:
        ordered_events = events.copy()
        rng = random.Random(f"{room.room_code}-{participant.id if participant else 'host'}")
        rng.shuffle(ordered_events)

    return render(
        request,
        "investigation/timeline.html",
        {
            "room": room,
            "participant": participant,
            "is_host": is_host,
            "events": ordered_events,
            "submission": existing,
        },
    )


@login_required
def final_accusation(request, room_code):
    room, participant, is_host = _require_participant(request, room_code)
    if not participant and not is_host:
        return redirect("join_room_code", room_code=room.room_code)
    if not is_host and room.status == "WAITING":
        return redirect("lobby", room_code=room.room_code)

    existing = (
        Accusation.objects.filter(participant=participant, room=room).select_related("suspect").first()
        if participant
        else None
    )
    if existing:
        return redirect("results_view", room_code=room.room_code)

    suspects = room.case.suspects.all().order_by("id")
    weapon_choices = room.case.weapon_choices or [room.case.correct_weapon]
    motive_choices = room.case.motive_choices or [room.case.motive]

    if request.method == "POST":
        if not participant:
            messages.info(request, "Hosts do not submit accusations.")
            return redirect("game_view", room_code=room.room_code)
        if room.status != "ACTIVE":
            messages.warning(request, "Accusations can only be submitted while the investigation is active.")
            return redirect("game_view", room_code=room.room_code)

        suspect_id = request.POST.get("suspect")
        weapon = request.POST.get("weapon", "").strip()
        motive = request.POST.get("motive", "").strip()
        explanation = request.POST.get("explanation", "").strip()

        suspect = get_object_or_404(Suspect, id=suspect_id, case=room.case)
        if not weapon or not motive or len(explanation) < 15:
            messages.error(request, "Please select suspect, weapon, motive, and provide at least 15 characters of reasoning.")
            return render(
                request,
                "investigation/accuse.html",
                {
                    "room": room,
                    "participant": participant,
                    "suspects": suspects,
                    "weapon_choices": weapon_choices,
                    "motive_choices": motive_choices,
                },
            )

        is_correct_culprit = bool(suspect.is_culprit)
        points_earned = 0
        if is_correct_culprit:
            points_earned += 150
            total_sec = max(1, room.duration_minutes * 60)
            time_bonus = int(50 * (room.seconds_remaining / total_sec))
            points_earned += time_bonus
            if len(explanation) >= 40:
                points_earned += 20
        if weapon.lower() == room.case.correct_weapon.lower():
            points_earned += 40
        if motive.lower() == room.case.motive.lower():
            points_earned += 40

        Accusation.objects.create(
            participant=participant,
            room=room,
            suspect=suspect,
            weapon=weapon,
            motive=motive,
            explanation=explanation,
            is_correct_culprit=is_correct_culprit,
            points_earned=points_earned,
        )

        if points_earned > 0:
            award_points(participant, "Final Accusation Evaluation", points_earned)
            User.objects.filter(pk=participant.user_id).update(
                total_xp=F("total_xp") + points_earned
            )

        messages.success(
            request,
            "Your final accusation is sealed in the case vault! Wait for the Host to reveal the truth.",
        )
        return redirect("results_view", room_code=room.room_code)

    return render(
        request,
        "investigation/accuse.html",
        {
            "room": room,
            "participant": participant,
            "is_host": is_host,
            "suspects": suspects,
            "weapon_choices": weapon_choices,
            "motive_choices": motive_choices,
        },
    )
