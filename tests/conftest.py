import pytest

from apps.accounts.services import create_librarian
from apps.catalog.services import add_book
from apps.membership import services as membership_services

PASSWORD = "Str0ng-pass-123"


@pytest.fixture
def librarian(db):
    return create_librarian(username="librarian", password=PASSWORD, name="Head Librarian")


@pytest.fixture
def make_member(librarian):
    counter = {"n": 0}

    def _make(name: str = "", **kwargs):
        counter["n"] += 1
        n = counter["n"]
        request = membership_services.submit_request(
            name=name or f"Member {n}", email=f"member{n}@example.com", phone="+20 100 000 0000"
        )
        return membership_services.approve_request(
            request.pk, librarian=librarian, username=f"member{n}", temporary_password=PASSWORD
        )

    return _make


@pytest.fixture
def member(make_member):
    return make_member("Alice")


@pytest.fixture
def make_book(db):
    def _make(title: str = "Clean Code", total_quantity: int = 3, **kwargs):
        defaults = {"author": "Robert Martin", "isbn": None, "category": "Software"}
        defaults.update(kwargs)
        return add_book(title=title, total_quantity=total_quantity, **defaults)

    return _make


@pytest.fixture
def librarian_client(client, librarian):
    client.login(username="librarian", password=PASSWORD)
    return client


@pytest.fixture
def member_client(client, member):
    client.login(username=member.user_account.username, password=PASSWORD)
    return client
