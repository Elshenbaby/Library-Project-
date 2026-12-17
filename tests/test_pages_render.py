import pytest
from django.test import Client
from django.urls import reverse

from apps.circulation.services import borrow_books, process_return
from apps.membership.services import submit_request


@pytest.mark.django_db
def test_every_page_renders_with_data(librarian_client, librarian, member, make_book):
    client = Client()
    book = make_book(isbn="9780132350884")
    loan = borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    process_return(transaction_id=loan.pk, librarian=librarian, items=[(loan.items.get().pk, 1)])
    pending = submit_request(name="Pending", email="pending@example.com", phone="0123456789")

    public = [
        reverse("common:home"),
        reverse("catalog:search"),
        reverse("catalog:detail", args=[book.pk]),
        reverse("membership:apply"),
        reverse("membership:apply_done"),
        reverse("accounts:login"),
    ]
    librarian_pages = [
        reverse("dashboard:index"),
        reverse("catalog:manage"),
        reverse("catalog:add"),
        reverse("catalog:edit", args=[book.pk]),
        reverse("catalog:confirm_remove", args=[book.pk]),
        reverse("membership:request_list"),
        reverse("membership:request_list") + "?show=all",
        reverse("membership:request_detail", args=[pending.pk]),
        reverse("membership:request_detail", args=[member.membership_request.pk]),
        reverse("membership:member_list"),
        reverse("membership:member_detail", args=[member.pk]),
        reverse("circulation:loan_list"),
        reverse("circulation:loan_list") + "?show=overdue",
        reverse("circulation:loan_list") + "?show=all",
        reverse("circulation:loan_detail", args=[loan.pk]),
        reverse("circulation:return", args=[loan.pk]),
        reverse("circulation:borrow_select_member") + "?q=alice",
        reverse("circulation:borrow", args=[member.pk]),
        reverse("accounts:password_change"),
    ]
    for url in public:
        assert client.get(url).status_code == 200, url
    for url in librarian_pages:
        assert librarian_client.get(url).status_code == 200, url


@pytest.mark.django_db
def test_member_pages_render(member_client, member, librarian, make_book):
    borrow_books(member_id=member.pk, librarian=librarian, items=[(make_book().pk, 1)])
    for name in ["circulation:my_loans", "circulation:my_history", "accounts:password_change"]:
        assert member_client.get(reverse(name)).status_code == 200, name
