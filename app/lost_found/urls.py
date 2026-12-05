from django.urls import path

from . import views

app_name = "lost_found"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("report/", views.create_report, name="create"),
    path("<int:pk>/resolve/", views.resolve_report, name="resolve"),
    path("<int:pk>/delete/", views.delete_report, name="delete"),
]
