from django.urls import path

from . import views

app_name = "membership"

urlpatterns = [
    path("apply/", views.apply, name="apply"),
    path("apply/done/", views.apply_done, name="apply_done"),
    path("requests/", views.request_list, name="request_list"),
    path("requests/<int:request_id>/", views.request_detail, name="request_detail"),
    path("requests/<int:request_id>/reject/", views.reject, name="reject"),
    path("members/", views.member_list, name="member_list"),
    path("members/<int:member_id>/", views.member_detail, name="member_detail"),
    path("members/<int:member_id>/deactivate/", views.deactivate, name="deactivate"),
    path("members/<int:member_id>/reactivate/", views.reactivate, name="reactivate"),
]
