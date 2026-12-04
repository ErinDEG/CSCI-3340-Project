from django.conf import settings
from django.db import models


class Report(models.Model):
    class Kind(models.TextChoices):
        LOST = "lost", "Lost"
        FOUND = "found", "Found"

    item_name = models.CharField(max_length=100)
    kind = models.CharField(max_length=5, choices=Kind.choices)
    description = models.TextField()
    location = models.CharField(max_length=200)
    resolved = models.BooleanField(default=False)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
