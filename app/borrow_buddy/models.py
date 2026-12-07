from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Listing(models.Model):
    class Type(models.TextChoices):
        BORROW = "borrow", "Borrowing"
        RENT = "rent", "Renting"
        SELL = "sell", "Selling"

    class Category(models.TextChoices):
        ELECTRONICS = "electronics", "Electronics"
        TEXTBOOKS = "textbooks", "Textbooks"
        CALCULATORS = "calculators", "Calculators"
        SCHOOL_SUPPLIES = "school_supplies", "School supplies"
        LAB_EQUIPMENT = "lab_equipment", "Lab equipment"
        SPORTS_OUTDOORS = "sports_outdoors", "Sports & outdoors"
        TOOLS_HARDWARE = "tools_hardware", "Tools & hardware"
        DORM_HOUSEHOLD = "dorm_household", "Dorm & household"
        CLOTHING_ACCESSORIES = "clothing_accessories", "Clothing & accessories"
        GAMES_HOBBIES = "games_hobbies", "Games & hobbies"
        OTHER = "other", "Other"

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
    photo = models.ImageField(upload_to="easyborrow/", blank=True)
    item_name = models.CharField(max_length=100)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(max_length=1000)
    meeting_location = models.CharField(max_length=150)
    listing_type = models.CharField(max_length=6, choices=Type.choices, default=Type.BORROW)
    pricing = models.CharField(max_length=8, choices=Pricing.choices, default=Pricing.FREE)
    price = models.DecimalField(
        max_digits=7, decimal_places=2, default=0, blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    period = models.CharField(max_length=8, choices=Period.choices, blank=True, default="")
    duration = models.PositiveSmallIntegerField(
        blank=True, null=True, validators=[MinValueValidator(1)],
    )
    duration_unit = models.CharField(max_length=8, choices=Period.choices, blank=True, default="")
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(listing_type="borrow", pricing="free", price=0, period="")
                    | models.Q(listing_type__in=["rent", "sell"], pricing="fixed", price__gt=0, period="")
                    | models.Q(
                        listing_type="rent", pricing="periodic", price__gt=0,
                        period__in=["day", "week", "month", "semester"],
                    )
                ),
                name="borrow_buddy_valid_pricing",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(duration__isnull=True, duration_unit="")
                    | models.Q(
                        listing_type__in=["borrow", "rent"], duration__isnull=False, duration__gt=0,
                        duration_unit__in=["day", "week", "month", "semester"],
                    )
                ),
                name="borrow_buddy_valid_duration",
            ),
        ]

    def __str__(self):
        return self.item_name

    @property
    def unavailable_label(self):
        return {
            self.Type.BORROW: "Borrowed",
            self.Type.RENT: "Rented",
            self.Type.SELL: "Sold",
        }[self.listing_type]


class Inquiry(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="inquiries")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class InquiryMessage(models.Model):
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField(max_length=1000)
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["pk"]
