from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import UserAccount
from apps.accounts.services import create_librarian


class Command(BaseCommand):
    help = "Create a librarian account (user_accounts row with role LIBRARIAN plus librarians profile)."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--name", required=True, help="Librarian display name.")
        parser.add_argument("--password", help="Omit to be prompted securely.")

    def handle(self, *args, username, name, password, **options):
        if UserAccount.objects.filter(username=username).exists():
            raise CommandError(f"Username {username!r} is already taken.")
        if password is None:
            password = getpass("Password: ")
            if password != getpass("Password (again): "):
                raise CommandError("Passwords do not match.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        librarian = create_librarian(username=username, password=password, name=name)
        self.stdout.write(self.style.SUCCESS(f"Librarian {librarian.name!r} created."))
