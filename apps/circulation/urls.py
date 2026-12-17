from django.urls import path

from . import views

app_name = "circulation"

urlpatterns = [
    path("circulation/", views.loan_list, name="loan_list"),
    path("circulation/loans/<int:transaction_id>/", views.loan_detail, name="loan_detail"),
    path("circulation/loans/<int:transaction_id>/return/", views.process_return, name="return"),
    path("circulation/borrow/", views.borrow_select_member, name="borrow_select_member"),
    path("circulation/borrow/<int:member_id>/", views.borrow, name="borrow"),
    path("my/loans/", views.my_loans, name="my_loans"),
    path("my/history/", views.my_history, name="my_history"),
]
