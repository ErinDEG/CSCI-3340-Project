from django.conf import settings
from django.db import models


class StudyGroup(models.Model):
    name = models.CharField(max_length=100)
    course = models.CharField(max_length=60)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="created_study_groups",
    )
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="study_groups")

    class Meta:
        ordering = ["course", "name", "pk"]

    def __str__(self):
        return f"{self.course}: {self.name}"
