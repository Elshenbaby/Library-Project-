import pytest
from django.urls import reverse

from apps.accounts.models import UserAccount
from apps.circulation.services import borrow_books
from apps.common.exceptions import BusinessRuleError
from apps.membership import services
from apps.membership.models import Member, MembershipRequest

from .conftest import PASSWORD


@pytest.mark.django_db
def test_ac02_visitor_submits_request_stored_as_pending(client):
    response = client.post(
        reverse("membership:apply"),
        {"name": "Bob", "email": "Bob@Example.com", "phone": "+20 111 222 3333"},
    )
    assert response.status_code == 302
    request = MembershipRequest.objects.get()
    assert (request.status, request.email) == ("PENDING", "bob@example.com")


@pytest.mark.django_db
def test_request_requires_name_email_phone(client):
    response = client.post(reverse("membership:apply"), {"name": "", "email": "bad", "phone": "x"})
    assert response.status_code == 200
    assert set(response.context["form"].errors) == {"name", "email", "phone"}
    assert not MembershipRequest.objects.exists()


@pytest.mark.django_db
def test_ac04_librarian_approves_request_creating_member_and_account(librarian_client, librarian, client):
    request = services.submit_request(name="Bob", email="bob@example.com", phone="+20 111 222 3333")
    response = librarian_client.post(
        reverse("membership:request_detail", args=[request.pk]),
        {"username": "bob", "temporary_password": PASSWORD},
    )
    assert response.status_code == 302

    request.refresh_from_db()
    member = Member.objects.get()
    assert request.status == "APPROVED"
    assert request.reviewed_by == librarian and request.reviewed_at is not None
    assert request.member == member
    assert member.status == "ACTIVE" and member.membership_date is not None
    assert member.user_account.role == UserAccount.Role.MEMBER

    client.logout()
    assert client.login(username="bob", password=PASSWORD)


@pytest.mark.django_db
def test_approving_already_processed_request_shows_error(librarian_client, librarian):
    request = services.submit_request(name="Bob", email="bob@example.com", phone="0123456789")
    services.reject_request(request.pk, librarian=librarian)
    response = librarian_client.post(
        reverse("membership:request_detail", args=[request.pk]),
        {"username": "bob", "temporary_password": PASSWORD},
        follow=True,
    )
    assert "already been rejected" in response.content.decode()
    assert not Member.objects.exists()


@pytest.mark.django_db
def test_br10_rejected_request_stays_recorded_and_grants_nothing(librarian):
    request = services.submit_request(name="Eve", email="eve@example.com", phone="0123456789")
    services.reject_request(request.pk, librarian=librarian)
    request.refresh_from_db()
    assert request.status == "REJECTED" and request.reviewed_by == librarian
    assert not Member.objects.exists()
    with pytest.raises(BusinessRuleError):
        services.approve_request(request.pk, librarian=librarian, username="eve", temporary_password=PASSWORD)


@pytest.mark.django_db
def test_ac03_pending_request_does_not_permit_borrowing(librarian, make_book):
    services.submit_request(name="Pat", email="pat@example.com", phone="0123456789")
    book = make_book()
    assert not Member.objects.exists()
    with pytest.raises(BusinessRuleError):
        borrow_books(member_id=999, librarian=librarian, items=[(book.pk, 1)])


@pytest.mark.django_db
def test_duplicate_pending_request_and_existing_member_email_rejected(member):
    with pytest.raises(BusinessRuleError):
        services.submit_request(name="Again", email=member.email.upper(), phone="0123456789")
    services.submit_request(name="New", email="new@example.com", phone="0123456789")
    with pytest.raises(BusinessRuleError):
        services.submit_request(name="New", email="new@example.com", phone="0123456789")


@pytest.mark.django_db
def test_fr14_librarian_updates_member(librarian_client, member, make_member):
    other = make_member()
    url = reverse("membership:member_detail", args=[member.pk])
    response = librarian_client.post(url, {"name": "Alice B", "email": other.email, "phone": "0123456789"})
    assert response.status_code == 200
    assert "email" in response.context["form"].errors

    librarian_client.post(url, {"name": "Alice B", "email": "alice.b@example.com", "phone": "0123456789"})
    member.refresh_from_db()
    assert (member.name, member.email) == ("Alice B", "alice.b@example.com")


@pytest.mark.django_db
def test_fr15_deactivation_blocks_borrowing_and_login(librarian_client, member, make_book, librarian, client):
    librarian_client.post(reverse("membership:deactivate", args=[member.pk]))
    member.refresh_from_db()
    assert member.status == "INACTIVE" and not member.user_account.is_active
    with pytest.raises(BusinessRuleError) as exc:
        borrow_books(member_id=member.pk, librarian=librarian, items=[(make_book().pk, 1)])
    assert exc.value.rule == "BR-01"

    client.logout()
    assert not client.login(username=member.user_account.username, password=PASSWORD)

    services.reactivate_member(member.pk)
    assert client.login(username=member.user_account.username, password=PASSWORD)
