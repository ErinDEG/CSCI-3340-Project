from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver


class Report(models.Model): #model based on a Report to be stored in database. This is a table defined in the DB.
    class Kind(models.TextChoices): #class that defines allowed types of reports created

        #2 parts for these constant variables. the first one is the value stored in the DB. The second is the label read by users.
        LOST = "lost", "Lost"
        FOUND = "found", "Found"

    #the following are variables stored as column in the DB.
    item_name = models.CharField(max_length=100)
    kind = models.CharField(max_length=5, choices=Kind.choices)
    description = models.TextField()
    location = models.CharField(max_length=200)
    photo = models.ImageField(upload_to="lost-found/", blank=True)
    resolved = models.BooleanField(default=False)

    # important, this one links each report to only one author/user. If an account is deleted, created reports also get deleted.
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

class Claim(models.Model):
    """A private conversation between one claimant and the report author."""

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="claims")
    claimant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["report", "claimant"], name="unique_report_claimant"),
        ]


class ClaimMessage(models.Model):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    body = models.TextField(max_length=1000)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]


@receiver(post_delete, sender=Report)
def delete_report_photo(sender, instance, using, **kwargs):
    """Remove the uploaded file after the report deletion commits."""
    photo = instance.photo
    if photo:
        transaction.on_commit(lambda: photo.storage.delete(photo.name), using=using, robust=True)
