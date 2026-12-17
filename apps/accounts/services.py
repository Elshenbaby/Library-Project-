from django.db import transaction

from .models import Librarian, UserAccount


@transaction.atomic
def create_librarian(*, username: str, password: str, name: str) -> Librarian:
    account = UserAccount.objects.create_user(
        username=username, password=password, role=UserAccount.Role.LIBRARIAN
    )
    return Librarian.objects.create(user_account=account, name=name)
