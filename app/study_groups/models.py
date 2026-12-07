from django.conf import settings
from django.db import models


class StudyGroup(models.Model):
    name = models.CharField(max_length=100)
    course = models.CharField(max_length=60)
    description = models.TextField(max_length=500, blank=True)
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
