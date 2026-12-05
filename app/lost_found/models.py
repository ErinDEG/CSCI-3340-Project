from django.conf import settings
from django.db import models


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
    resolved = models.BooleanField(default=False)

    # important, this one links each report to only one author/user. If an account is deleted, created reports also get deleted.
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
