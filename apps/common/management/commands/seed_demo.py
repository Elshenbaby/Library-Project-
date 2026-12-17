"""Demo data covering every circulation and membership state in the handoff.

All records are created through the service layer, so every business rule applies.
Only dates are shifted afterwards, to simulate past loans, returns, and overdue items.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Librarian, UserAccount
from apps.accounts.services import create_librarian
from apps.catalog.models import Book
from apps.catalog.services import add_book
from apps.circulation.models import BorrowingItem, BorrowingTransaction, ReturnItem, ReturnTransaction
from apps.circulation.services import borrow_books, process_return
from apps.membership import services as membership
from apps.membership.models import Member, MembershipRequest

DEMO_PASSWORD = "Str0ng-pass-123"

BOOKS = [
    ("Clean Code", "Robert C. Martin", "9780132350884", "Software Engineering", 4),
    ("The Pragmatic Programmer", "Andrew Hunt", "9780135957059", "Software Engineering", 3),
    ("Design Patterns", "Erich Gamma", "9780201633610", "Software Engineering", 2),
    ("Refactoring", "Martin Fowler", "9780134757599", "Software Engineering", 2),
    ("Software Engineering", "Ian Sommerville", "9780133943030", "Software Engineering", 5),
    ("Introduction to Algorithms", "Thomas H. Cormen", "9780262046305", "Computer Science", 5),
    ("Structure and Interpretation of Computer Programs", "Harold Abelson", "9780262510875", "Computer Science", 2),
    ("Operating System Concepts", "Abraham Silberschatz", "9781119800361", "Computer Science", 3),
    ("Computer Networking", "James Kurose", "9780136681557", "Computer Science", 3),
    ("Database System Concepts", "Abraham Silberschatz", "9780078022159", "Databases", 3),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "9781449373320", "Databases", 2),
    ("Calculus", "James Stewart", "9781285740621", "Mathematics", 6),
    ("Linear Algebra Done Right", "Sheldon Axler", "9783031410253", "Mathematics", 2),
    ("Discrete Mathematics and Its Applications", "Kenneth Rosen", "9781259676512", "Mathematics", 4),
    ("A Brief History of Time", "Stephen Hawking", "9780553380163", "Physics", 2),
    ("The Feynman Lectures on Physics", "Richard Feynman", "9780465023820", "Physics", 1),
    ("Thinking, Fast and Slow", "Daniel Kahneman", "9780374533557", "Psychology", 3),
    ("The Design of Everyday Things", "Don Norman", "9780465050659", "Design", 2),
    ("Palace Walk", "Naguib Mahfouz", "9780385264662", "Literature", 3),
    ("Season of Migration to the North", "Tayeb Salih", "9781590173022", "Literature", 2),
    ("The Yacoubian Building", "Alaa Al Aswany", "9780061878138", "Literature", 2),
    ("One Thousand and One Nights", "Anonymous", None, "Literature", 1),
    ("Sapiens", "Yuval Noah Harari", "9780062316097", "History", 3),
    ("The Story of Egypt", "Joann Fletcher", "9781681774329", "History", 1),
]

MEMBERS = [
    # username, name, email, phone, months since joining
    ("sara", "Sara Ahmed", "sara@example.com", "+20 100 123 4567", 6),
    ("omar", "Omar Hassan", "omar@example.com", "+20 111 765 4321", 4),
    ("laila", "Laila Mostafa", "laila@example.com", "+20 122 555 0101", 3),
    ("youssef", "Youssef Adel", "youssef@example.com", "+20 106 333 7788", 8),
    ("nour", "Nour El-Din", "nour@example.com", "+20 128 444 9090", 0),
]

PENDING_REQUESTS = [
    ("Ahmed Ali", "ahmed.ali@example.com", "+20 100 999 1111"),
    ("Mariam Khaled", "mariam@example.com", "+20 111 888 2222"),
    ("Karim Fathy", "karim@example.com", "+20 122 777 3333"),
]


class Command(BaseCommand):
    help = "Load demo data covering every LMS scenario. Use --reset to wipe LMS data first."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing LMS data before seeding.")

    @transaction.atomic
    def handle(self, *args, reset: bool, **options):
        if reset:
            self._reset()
        elif Book.objects.exists() or Member.objects.exists():
            self.stdout.write(self.style.WARNING("Data already exists. Run with --reset to replace it."))
            return

        self.today = timezone.localdate()
        head = create_librarian(username="librarian", password=DEMO_PASSWORD, name="Head Librarian")
        mona = create_librarian(username="mona", password=DEMO_PASSWORD, name="Mona Ibrahim")
        books = {
            title: add_book(title=title, author=author, isbn=isbn, category=category, total_quantity=qty)
            for title, author, isbn, category, qty in BOOKS
        }
        members = {}
        for username, name, email, phone, months in MEMBERS:
            request = membership.submit_request(name=name, email=email, phone=phone)
            member = membership.approve_request(
                request.pk, librarian=head, username=username, temporary_password=DEMO_PASSWORD
            )
            joined = self.today - timedelta(days=30 * months)
            Member.objects.filter(pk=member.pk).update(membership_date=joined)
            MembershipRequest.objects.filter(pk=request.pk).update(
                submitted_at=timezone.now() - timedelta(days=30 * months + 2),
                reviewed_at=timezone.now() - timedelta(days=30 * months),
            )
            members[username] = member

        def loan(member, librarian, days_ago, items):
            transaction_ = borrow_books(
                member_id=members[member].pk,
                librarian=librarian,
                items=[(books[title].pk, qty) for title, qty in items],
            )
            borrowed = self.today - timedelta(days=days_ago)
            BorrowingTransaction.objects.filter(pk=transaction_.pk).update(
                borrowing_date=borrowed, due_date=borrowed + timedelta(days=14)
            )
            return transaction_

        def give_back(transaction_, librarian, days_ago, items):
            by_title = {i.book.title: i.pk for i in transaction_.items.select_related("book")}
            ret = process_return(
                transaction_id=transaction_.pk,
                librarian=librarian,
                items=[(by_title[title], qty) for title, qty in items],
            )
            ReturnTransaction.objects.filter(pk=ret.pk).update(
                return_date=timezone.now() - timedelta(days=days_ago)
            )

        # Laila: history only — two loans, both fully returned.
        old = loan("laila", head, 60, [("Palace Walk", 1), ("Sapiens", 1)])
        give_back(old, head, 50, [("Palace Walk", 1), ("Sapiens", 1)])
        old = loan("laila", mona, 25, [("Calculus", 2)])
        give_back(old, mona, 12, [("Calculus", 2)])

        # Youssef: returned everything, then was deactivated (cannot log in or borrow).
        old = loan("youssef", head, 90, [("Computer Networking", 1)])
        give_back(old, head, 80, [("Computer Networking", 1)])
        membership.deactivate_member(members["youssef"].pk)

        # Sara: one overdue loan, one partially returned loan, one past loan returned.
        old = loan("sara", head, 45, [("The Design of Everyday Things", 1)])
        give_back(old, head, 35, [("The Design of Everyday Things", 1)])
        loan("sara", head, 20, [("The Feynman Lectures on Physics", 1)])  # overdue, last copy
        partial = loan("sara", mona, 5, [("Clean Code", 1), ("Refactoring", 1)])
        give_back(partial, mona, 2, [("Refactoring", 1)])

        # Omar: at the five-copy limit across two transactions; one of them overdue.
        loan("omar", head, 18, [("Introduction to Algorithms", 2), ("Linear Algebra Done Right", 1)])
        loan("omar", mona, 3, [("Design Patterns", 1), ("The Story of Egypt", 1)])

        # Nour: brand-new member with no loans — use her to test borrowing.

        for name, email, phone in PENDING_REQUESTS:
            membership.submit_request(name=name, email=email, phone=phone)
        rejected = membership.submit_request(name="Test Applicant", email="test@example.com", phone="0100000000")
        membership.reject_request(rejected.pk, librarian=mona)

        self._report()

    def _reset(self):
        ReturnItem.objects.all().delete()
        ReturnTransaction.objects.all().delete()
        BorrowingItem.objects.all().delete()
        BorrowingTransaction.objects.all().delete()
        MembershipRequest.objects.all().delete()
        Member.objects.all().delete()
        Librarian.objects.filter(user_account__is_superuser=False).delete()
        UserAccount.objects.filter(is_superuser=False).delete()
        Book.objects.all().delete()

    def _report(self):
        lines = [
            "",
            "Demo data loaded. Every account uses the password: " + DEMO_PASSWORD,
            "",
            "  LIBRARIANS",
            "    librarian   Head Librarian",
            "    mona        Mona Ibrahim",
            "",
            "  MEMBERS",
            "    sara        1 overdue loan, 1 partially returned loan, past history",
            "    omar        at the 5-copy limit (cannot borrow more), 1 overdue loan",
            "    laila       no current loans, full borrowing history",
            "    nour        new member, no loans (try borrowing for her)",
            "    youssef     DEACTIVATED (cannot log in or borrow)",
            "",
            f"  {Book.objects.count()} books, "
            f"{MembershipRequest.objects.filter(status='PENDING').count()} pending requests, "
            f"{MembershipRequest.objects.filter(status='REJECTED').count()} rejected request",
        ]
        self.stdout.write(self.style.SUCCESS("\n".join(lines)))
