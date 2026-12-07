from datetime import timezone

from django.conf import settings
from django.db import models


class StudyGroup(models.Model):
    name = models.CharField(max_length=100)
    course = models.CharField(max_length=60)
    description = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=150, blank=True)
    starts_at = models.DateTimeField(blank=True, null=True)
    ends_at = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="created_study_groups",
    )
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="study_groups")
    removed_members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="removed_from_study_groups", blank=True
    )

    class Meta:
        ordering = ["course", "name", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(location="", starts_at__isnull=True, ends_at__isnull=True)
                    | (
                        ~models.Q(location="")
                        & models.Q(starts_at__isnull=False, ends_at__isnull=False)
                        & models.Q(ends_at__gt=models.F("starts_at"))
                    )
                ),
                name="study_group_valid_meetup",
            ),
        ]

    @property
    def duration_label(self):
        if self.starts_at is None or self.ends_at is None:
            return ""
        elapsed = self.ends_at.astimezone(timezone.utc) - self.starts_at.astimezone(timezone.utc)
        hours, minutes = divmod(int(elapsed.total_seconds()) // 60, 60)
        parts = []
        if hours:
            parts.append(f"{hours} hr")
        if minutes:
            parts.append(f"{minutes} min")
        return " ".join(parts) or "Less than 1 min"

    def __str__(self):
        return f"{self.course}: {self.name}"


class GroupMessage(models.Model):
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
