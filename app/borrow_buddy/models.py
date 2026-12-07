from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Listing(models.Model):
    class Pricing(models.TextChoices):
        FREE = "free", "Free"
        FIXED = "fixed", "Set price"
        PERIODIC = "periodic", "Price per period"

    class Period(models.TextChoices):
        DAY = "day", "Day"
        WEEK = "week", "Week"
        MONTH = "month", "Month"
        SEMESTER = "semester", "Semester"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    meeting_location = models.CharField(max_length=150)
    pricing = models.CharField(max_length=8, choices=Pricing.choices, default=Pricing.FREE)
    price = models.DecimalField(
        max_digits=7, decimal_places=2, default=0, blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    period = models.CharField(max_length=8, choices=Period.choices, blank=True, default="")
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(pricing="free", price=0, period="")
                    | models.Q(pricing="fixed", price__gt=0, period="")
                    | models.Q(
                        pricing="periodic", price__gt=0,
                        period__in=["day", "week", "month", "semester"],
                    )
                ),
                name="borrow_buddy_valid_pricing",
            ),
        ]

    def __str__(self):
        return self.item_name


class Inquiry(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="inquiries")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField(max_length=1000)
    reply = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
