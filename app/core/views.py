from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.utils import timezone

from bulletin.models import Announcement
from events.models import events_with_rsvps

from .forms import ProfileForm


def home(request):
    if not request.user.is_authenticated:
        return render(request, "homepage/home.html")

    now = timezone.now()
    end_date = timezone.localdate(now) + timedelta(days=7)
    week_end = timezone.make_aware(datetime.combine(end_date, time.min))
    events = events_with_rsvps(request.user).order_by("starts_at", "pk")
    return render(
        request,
        "homepage/home.html",
        {
            "weekly_events": events.filter(starts_at__gte=now, starts_at__lt=week_end)[:3],
            "announcements": Announcement.objects.all()[:3],
            "upcoming_rsvps": events.filter(is_going=True, rsvp_deadline__gte=now)[:5],
            "joined_groups": request.user.study_groups.all(),
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            user.save(update_fields=["first_name", "last_name"])
            messages.success(request, "Your profile was saved.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)

    return render(request, "accounts/profile.html", {"form": form})
