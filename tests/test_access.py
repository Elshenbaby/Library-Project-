import pytest
from django.urls import reverse

from apps.accounts.models import UserAccount

LIBRARIAN_GET_URLS = [
    ("dashboard:index", []),
    ("catalog:manage", []),
    ("catalog:add", []),
    ("membership:request_list", []),
    ("membership:member_list", []),
    ("circulation:loan_list", []),
    ("circulation:borrow_select_member", []),
]


@pytest.mark.django_db
@pytest.mark.parametrize("name,args", LIBRARIAN_GET_URLS)
def test_ac12_anonymous_redirected_to_login(client, name, args):
    response = client.get(reverse(name, args=args))
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
@pytest.mark.parametrize("name,args", LIBRARIAN_GET_URLS)
def test_ac12_member_cannot_perform_librarian_operations(member_client, name, args):
    assert member_client.get(reverse(name, args=args)).status_code == 403


@pytest.mark.django_db
def test_member_cannot_borrow_for_themselves(member_client, member, make_book):
    book = make_book()
    response = member_client.post(
        reverse("circulation:borrow", args=[member.pk]),
        {"form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "0", "form-0-book": book.pk, "form-0-quantity": "1"},
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_librarian_cannot_use_member_pages(librarian_client):
    assert librarian_client.get(reverse("circulation:my_loans")).status_code == 403


@pytest.mark.django_db
def test_nfr02_passwords_are_hashed(member):
    account = UserAccount.objects.get(pk=member.user_account_id)
    assert account.password.startswith(("pbkdf2_", "argon2", "bcrypt", "scrypt"))


@pytest.mark.django_db
def test_login_redirects_by_role(client, librarian, member):
    from .conftest import PASSWORD

    response = client.post(reverse("accounts:login"), {"username": "librarian", "password": PASSWORD})
    assert response.url == reverse("dashboard:index")
    client.logout()
    response = client.post(
        reverse("accounts:login"), {"username": member.user_account.username, "password": PASSWORD}
    )
    assert response.url == reverse("circulation:my_loans")
