from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import AnnouncementForm
from .models import Announcement


def board(request):
    announcements = Announcement.objects.select_related("author")
    search = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if category not in Announcement.Category.values:
        category = ""
    if category:
        announcements = announcements.filter(category=category)
    if search:
        announcements = announcements.filter(
            Q(title__icontains=search) | Q(body__icontains=search)
        )

    return render(
        request,
        "bulletin/board.html",
        {
            "page_obj": Paginator(announcements, 10).get_page(request.GET.get("page")),
            "categories": Announcement.Category.choices,
            "category": category,
            "search": search,
        },
    )


@login_required
def announcement_form(request, pk=None):
    announcement = None
    if pk is not None:
        announcement = get_object_or_404(Announcement, pk=pk, author=request.user)
    data = request.POST if request.method == "POST" else None
    form = AnnouncementForm(data, instance=announcement)
    if request.method == "POST" and form.is_valid():
        saved_announcement = form.save(commit=False)
        saved_announcement.author = request.user
        saved_announcement.save()
        messages.success(
            request, "Announcement updated." if announcement else "Announcement posted."
        )
        return redirect("bulletin:board")
    return render(
        request, "bulletin/form.html", {"form": form, "announcement": announcement}
    )


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def delete_announcement(request, pk):
    announcement = get_object_or_404(Announcement, pk=pk, author=request.user)
    if request.method == "POST":
        announcement.delete()
        messages.success(request, "Announcement deleted.")
        return redirect("bulletin:board")
    return render(request, "bulletin/delete.html", {"announcement": announcement})
