from django.urls import path

from . import views

app_name = "borrow_buddy"

urlpatterns = [
    path("", views.available_listings, name="list"),
    path("mine/", views.my_listings, name="mine"),
    path("inquiries/", views.inquiries, name="inquiries"),
    path("inquiries/<int:pk>/", views.conversation, name="conversation"),
    path("inquiries/<int:pk>/reply/", views.conversation, name="reply"),
    path("list-item/", views.create_listing, name="create"),
    path("<int:pk>/", views.listing_detail, name="detail"),
    path("<int:pk>/inquire/", views.inquire, name="inquire"),
    path("<int:pk>/delete/", views.delete_listing, name="delete"),
    path("<int:pk>/borrowed/", views.set_availability, {"available": False}, name="borrowed"),
    path("<int:pk>/available/", views.set_availability, {"available": True}, name="available"),
]
