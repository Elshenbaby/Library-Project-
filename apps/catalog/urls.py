from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.search, name="search"),
    path("books/<int:book_id>/", views.detail, name="detail"),
    path("manage/", views.manage, name="manage"),
    path("manage/add/", views.add, name="add"),
    path("manage/<int:book_id>/edit/", views.edit, name="edit"),
    path("manage/<int:book_id>/remove/", views.confirm_remove, name="confirm_remove"),
    path("manage/<int:book_id>/remove/confirm/", views.remove, name="remove"),
]
