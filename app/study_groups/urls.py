from django.urls import path

from . import views

app_name = "study_groups"

urlpatterns = [
    path("", views.group_list, name="list"),
    path("create/", views.create_group, name="create"),
    path("<int:pk>/members/", views.group_members, name="members"),
    path("<int:pk>/schedule/", views.edit_schedule, name="schedule"),
    path("<int:pk>/join/", views.join_group, name="join"),
    path("<int:pk>/leave/", views.leave_group, name="leave"),
    path("<int:pk>/delete/", views.delete_group, name="delete"),
]
