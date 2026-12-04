from django.urls import path

from . import views

app_name = "study_groups"

urlpatterns = [
    path("", views.group_list, name="list"),
    path("create/", views.create_group, name="create"),
    path("<int:pk>/join/", views.join_group, name="join"),
    path("<int:pk>/leave/", views.leave_group, name="leave"),
]
