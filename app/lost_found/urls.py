from django.urls import path

from . import views

app_name = "lost_found"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("report/", views.report_form, name="create"),
    path("claims/", views.claim_list, name="claims"),
    path("claims/<int:pk>/", views.claim_thread, name="claim"),
    path("<int:pk>/edit/", views.report_form, name="edit"),
    path("<int:pk>/matches/", views.possible_matches, name="matches"),
    path("<int:pk>/claim/", views.start_claim, name="start_claim"),
    path("<int:pk>/resolve/", views.resolve_report, name="resolve"),
    path("<int:pk>/reopen/", views.reopen_report, name="reopen"),
    path("<int:pk>/delete/", views.delete_report, name="delete"),
]
