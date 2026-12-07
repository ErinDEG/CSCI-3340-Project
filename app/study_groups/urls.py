from django.urls import path

from . import views

app_name = "study_groups"

urlpatterns = [
    path("", views.group_list, name="list"),
    path("create/", views.group_form, name="create"),
    path("<int:pk>/", views.group_room, name="room"),
    path("<int:pk>/edit/", views.group_form, name="edit"),
    path("<int:pk>/members/<int:member_id>/remove/", views.remove_member, name="remove_member"),
    path("<int:pk>/members/<int:member_id>/allow/", views.allow_member, name="allow_member"),
    path(
        "<int:pk>/messages/<int:message_id>/delete/",
        views.delete_message,
        name="delete_message",
    ),
    path("<int:pk>/members/", views.group_members, name="members"),
    path("<int:pk>/schedule/", views.edit_schedule, name="schedule"),
    path("<int:pk>/join/", views.join_group, name="join"),
    path("<int:pk>/leave/", views.leave_group, name="leave"),
    path("<int:pk>/delete/", views.delete_group, name="delete"),
]
