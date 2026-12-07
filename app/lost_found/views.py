import re

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import ClaimMessageForm, ReportFilterForm, ReportForm
from .models import Claim, Report


@login_required
@require_safe
def report_list(request):
    params = request.GET.copy()
    params.setdefault("status", "open")
    filters = ReportFilterForm(params)
    filters.is_valid()
    reports = Report.objects.order_by("-pk")
    status = filters.cleaned_data.get("status", "open")
    if status != "all":
        reports = reports.filter(resolved=status == "resolved")
    if kind := filters.cleaned_data.get("kind"):
        reports = reports.filter(kind=kind)
    if location := filters.cleaned_data.get("location"):
        reports = reports.filter(location__icontains=location)
    if query := filters.cleaned_data.get("q"):
        reports = reports.filter(Q(item_name__icontains=query) | Q(description__icontains=query))
    page = Paginator(reports, 10).get_page(request.GET.get("page"))
    return render(request, "lost_found/list.html", {"page_obj": page, "filters": filters})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def report_form(request, pk=None):
    report = get_object_or_404(Report, pk=pk, author=request.user) if pk is not None else None
    previous_photo = report.photo if report else None
    posting = request.method == "POST"
    form = ReportForm(
        request.POST if posting else None, request.FILES if posting else None, instance=report,
    )
    if posting and form.is_valid():
        saved = form.save(commit=False)
        if report is None:
            saved.author = request.user
            saved.save()
            if saved.kind == Report.Kind.LOST:
                return redirect("lost_found:matches", pk=saved.pk)
        elif form.changed_data:
            saved.save(update_fields=form.changed_data)
            if previous_photo and previous_photo.name != saved.photo.name:
                # Keep the original file until the database change succeeds.
                transaction.on_commit(
                    lambda: previous_photo.storage.delete(previous_photo.name), robust=True,
                )
        return redirect("lost_found:list")
    return render(request, "lost_found/form.html", {"form": form, "report": report})


@login_required
@require_safe
def possible_matches(request, pk):
    report = get_object_or_404(Report, pk=pk, kind=Report.Kind.LOST, author=request.user)
    # Ignore generic words and rank reports that match both the name and location first.
    words = set(re.findall(r"[^\W\d_]{3,}", report.item_name.casefold()))
    words -= {"the", "and", "with", "for", "from", "lost", "missing"}
    by_name = Q(item_name__iexact=report.item_name)
    for word in sorted(words):
        by_name |= Q(item_name__iregex=rf"\b{re.escape(word)}\b")
    by_location = Q(location__iexact=report.location)
    matches = Report.objects.filter(
        by_name | by_location, kind=Report.Kind.FOUND, resolved=False,
    ).exclude(author=request.user).annotate(
        match_rank=Case(
            When(by_name & by_location, then=Value(2)), When(by_name, then=Value(1)), default=Value(0),
        ),
    ).order_by("-match_rank", "-pk")[:10]
    return render(request, "lost_found/matches.html", {"report": report, "matches": matches})


@login_required
@require_POST
def resolve_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user)
    report.resolved = True
    report.save(update_fields=["resolved"])
    return redirect(reverse("lost_found:list", query={"status": "resolved"}))


@login_required
@require_POST
def reopen_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user)
    report.resolved = False
    report.save(update_fields=["resolved"])
    return redirect("lost_found:list")


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def delete_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user)
    if request.method == "POST":
        report.delete()
        return redirect("lost_found:list")
    return render(request, "lost_found/confirm_delete.html", {"report": report})


@login_required
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def start_claim(request, pk):
    reports = Report.objects.exclude(author=request.user)
    if request.method == "POST":
        reports = reports.select_for_update()
    report = get_object_or_404(reports, pk=pk, kind=Report.Kind.FOUND)
    existing = report.claims.filter(claimant=request.user).first()
    if existing:
        return redirect("lost_found:claim", pk=existing.pk)
    if report.resolved:
        return render(request, "lost_found/claim_form.html", {"report": report}, status=409)
    form = ClaimMessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        # A repeated submission should open the existing thread without duplicating its first message.
        claim, created = Claim.objects.get_or_create(report=report, claimant=request.user)
        if created:
            claim.messages.create(author=request.user, body=form.cleaned_data["body"])
        return redirect("lost_found:claim", pk=claim.pk)
    return render(request, "lost_found/claim_form.html", {"report": report, "form": form})


@login_required
@never_cache
@require_safe
def claim_list(request):
    claims = Claim.objects.filter(Q(claimant=request.user) | Q(report__author=request.user))
    claims = claims.select_related("report__author", "claimant").order_by("-pk")
    page = Paginator(claims, 10).get_page(request.GET.get("page"))
    return render(request, "lost_found/claims.html", {"page_obj": page})


@login_required
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def claim_thread(request, pk):
    # Scope the lookup before loading messages, even when a user knows the claim's URL.
    claims = Claim.objects.select_related("report__author", "claimant").filter(
        Q(claimant=request.user) | Q(report__author=request.user),
    )
    claim = get_object_or_404(claims, pk=pk)
    form = ClaimMessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and not claim.report.resolved and form.is_valid():
        claim.messages.create(author=request.user, body=form.cleaned_data["body"])
        return redirect("lost_found:claim", pk=pk)
    paginator = Paginator(claim.messages.select_related("author"), 25)
    page = paginator.get_page(request.GET.get("page", paginator.num_pages))
    status = 409 if request.method == "POST" and claim.report.resolved else 200
    return render(
        request, "lost_found/claim.html", {"claim": claim, "form": form, "page_obj": page}, status=status,
    )
