from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ReportForm
from .models import Report


def report_list(request):
    reports = Report.objects.order_by("-pk")
    page = Paginator(reports, 10).get_page(request.GET.get("page"))
    return render(request, "lost_found/list.html", {"page_obj": page})


@login_required
@require_http_methods(["GET", "POST"])
def create_report(request):
    form = ReportForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.author = request.user
        report.save()
        return redirect("lost_found:list")
    return render(request, "lost_found/form.html", {"form": form})


@login_required
@require_POST
def resolve_report(request, pk):
    report = get_object_or_404(Report, pk=pk, author=request.user)
    report.resolved = True
    report.save(update_fields=["resolved"])
    return redirect("lost_found:list")
