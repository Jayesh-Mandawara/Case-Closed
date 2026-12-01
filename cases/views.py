from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CrimeCaseForm, EvidenceForm, SuspectForm, TimelineEventForm
from .models import CrimeCase


def case_catalog(request):
    cases = (
        CrimeCase.objects.filter(is_published=True)
        .annotate(
            suspect_count=Count("suspects", distinct=True),
            evidence_count=Count("evidence", distinct=True),
        )
        .order_by("id")
    )
    solved_case_ids = set()
    if request.user.is_authenticated:
        from investigations.models import SoloInvestigation

        solved_case_ids = set(
            SoloInvestigation.objects.filter(
                user=request.user, completed_at__isnull=False
            ).values_list("case_id", flat=True)
        )
    return render(
        request,
        "cases/catalog.html",
        {"cases": cases, "solved_case_ids": solved_case_ids},
    )


def case_preview(request, slug):
    case = get_object_or_404(CrimeCase, slug=slug, is_published=True)
    attempt = None
    if request.user.is_authenticated:
        from investigations.models import SoloInvestigation

        attempt = SoloInvestigation.objects.filter(user=request.user, case=case).first()
    return render(
        request,
        "cases/preview.html",
        {
            "case": case,
            "suspects": case.suspects.all().order_by("id"),
            "evidence_count": case.evidence.count(),
            "attempt": attempt,
        },
    )


def _require_host(request):
    return request.user.role == "HOST" or request.user.is_staff


@login_required
def case_list(request):
    if not _require_host(request):
        messages.error(request, "Only Hosts can access Case Management.")
        return redirect("dashboard")
    cases = CrimeCase.objects.prefetch_related("suspects", "evidence", "timeline").order_by("-created_at")
    return render(request, "cases/case_list.html", {"cases": cases})


@login_required
def case_create(request):
    if not _require_host(request):
        return redirect("dashboard")
    if request.method == "POST":
        form = CrimeCaseForm(request.POST)
        if form.is_valid():
            case = form.save()
            messages.success(request, f"Case '{case.title}' created. Now add suspects, evidence, and timeline events.")
            return redirect("case_detail", case_id=case.id)
    else:
        form = CrimeCaseForm()
    return render(request, "cases/case_create.html", {"form": form})


@login_required
def case_detail(request, case_id):
    if not _require_host(request):
        return redirect("dashboard")
    case = get_object_or_404(CrimeCase, id=case_id)
    suspect_form = SuspectForm()
    evidence_form = EvidenceForm()
    timeline_form = TimelineEventForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "toggle_publish":
            case.is_published = not case.is_published
            case.save(update_fields=["is_published"])
            messages.success(
                request,
                f"Case is now {'Published' if case.is_published else 'Unpublished'}.",
            )
            return redirect("case_detail", case_id=case.id)
        if action == "add_suspect":
            suspect_form = SuspectForm(request.POST)
            if suspect_form.is_valid():
                s = suspect_form.save(commit=False)
                s.case = case
                s.save()
                messages.success(request, f"Suspect '{s.name}' added.")
                return redirect("case_detail", case_id=case.id)
        elif action == "add_evidence":
            evidence_form = EvidenceForm(request.POST)
            if evidence_form.is_valid():
                ev = evidence_form.save(commit=False)
                ev.case = case
                ev.save()
                messages.success(request, f"Evidence '{ev.title}' added.")
                return redirect("case_detail", case_id=case.id)
        elif action == "add_timeline":
            timeline_form = TimelineEventForm(request.POST)
            if timeline_form.is_valid():
                te = timeline_form.save(commit=False)
                te.case = case
                te.save()
                messages.success(request, f"Timeline event '{te.title}' added.")
                return redirect("case_detail", case_id=case.id)

    return render(
        request,
        "cases/case_detail.html",
        {
            "case": case,
            "suspects": case.suspects.all(),
            "evidences": case.evidence.all(),
            "timeline_events": case.timeline.all(),
            "suspect_form": suspect_form,
            "evidence_form": evidence_form,
            "timeline_form": timeline_form,
        },
    )


@login_required
def seed_builtin_cases(request):
    if not _require_host(request):
        return redirect("dashboard")
    if request.method == "POST":
        call_command("seed_cases")
        messages.success(request, "Built-in mystery cases loaded and published!")
    return redirect("case_list")
