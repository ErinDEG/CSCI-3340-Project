from calendar import Calendar
from datetime import date, timedelta
from urllib.parse import urlencode

from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from events.models import Event


SAMPLE_MONTH = date(2026, 6, 1)
SAMPLE_EVENTS = (
    (date(2026, 5, 21), Event.Category.CIVIL, "Campus cleanup", "Student Plaza"),
    (date(2026, 6, 9), Event.Category.ACADEMIC, "Study session", "Library"),
    (date(2026, 6, 18), Event.Category.CLUBS, "Club meetup", "Student Union"),
    (date(2026, 7, 10), Event.Category.SPORTS, "Pickup volleyball", "Recreation Center"),
)


def preview_month(value):
    try:
        month = date.fromisoformat(f"{value}-01")
    except ValueError:
        return SAMPLE_MONTH
    return month if 2 <= month.year <= 9998 else SAMPLE_MONTH


@require_safe
def landing(request):
    month = preview_month(request.GET.get("month", ""))
    previous_month = (month - timedelta(days=1)).replace(day=1)
    next_month = (month + timedelta(days=32)).replace(day=1)
    today = timezone.localdate()
    category = request.GET.get("category", "")
    if category not in Event.Category.values:
        category = ""

    events = {
        day: {
            "date": day,
            "anchor": f"preview-event-{day.isoformat()}",
            "title": title,
            "location": location,
            "map_url": "https://www.google.com/maps/search/?"
            + urlencode({"api": 1, "query": location}),
        }
        for day, event_category, title, location in SAMPLE_EVENTS
        if month <= day < next_month and (not category or event_category == category)
    }
    highlighted_date = next(iter(events), None)
    weeks = [
        [
            {
                "date": day,
                "in_month": month <= day < next_month,
                "event": events.get(day),
                "highlighted": day == highlighted_date,
                "is_today": day == today,
            }
            for day in week
        ]
        for week in Calendar().monthdatescalendar(month.year, month.month)
    ]
    return render(
        request,
        "landing/index.html",
        {
            "month": month,
            "sample_month": SAMPLE_MONTH,
            "previous_month": previous_month if previous_month.year >= 2 else None,
            "next_month": next_month if next_month.year <= 9998 else None,
            "today_month": today.replace(day=1),
            "category": category,
            "categories": Event.Category.choices,
            "weeks": weeks,
            "agenda": list(events.values()),
        },
    )
