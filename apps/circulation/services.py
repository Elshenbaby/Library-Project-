"""Circulation business rules: UC-06 borrowing and returns.

Covers FR-16–28, FR-39 and BR-01, BR-03–09, BR-11, BR-12. Each operation runs in a
single database transaction and locks the rows it depends on (NFR-05), so concurrent
operations cannot oversell stock or exceed the member limit.
"""

from collections import defaultdict
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Librarian
from apps.catalog.models import Book
from apps.common.exceptions import BusinessRuleError
from apps.membership.models import Member

from . import selectors
from .constants import LOAN_PERIOD_DAYS, MAX_OUTSTANDING_COPIES
from .models import BorrowingItem, BorrowingTransaction, ReturnItem, ReturnTransaction


def _merge_quantities(lines) -> dict[int, int]:
    merged: dict[int, int] = defaultdict(int)
    for key, quantity in lines:
        if quantity is None or quantity < 0:
            raise BusinessRuleError("Quantities must be positive whole numbers.")
        if quantity:
            merged[int(key)] += quantity
    return dict(merged)


@transaction.atomic
def borrow_books(
    *, member_id: int, librarian: Librarian, items: list[tuple[int, int]]
) -> BorrowingTransaction:
    """Record one borrowing transaction for `items` given as (book_id, quantity) pairs."""
    requested = _merge_quantities(items)
    if not requested:
        raise BusinessRuleError("Select at least one book and quantity to borrow.", rule="BR-09")

    try:
        member = Member.objects.select_for_update().select_related("user_account").get(pk=member_id)
    except Member.DoesNotExist as exc:
        raise BusinessRuleError("A valid member is required for borrowing.", rule="BR-09") from exc
    if not member.is_active or not member.user_account.is_active:
        raise BusinessRuleError("Only approved, active members may borrow books.", rule="BR-01")

    books = {b.pk: b for b in Book.objects.select_for_update().filter(pk__in=requested).order_by("pk")}
    missing = set(requested) - set(books)
    if missing:
        raise BusinessRuleError("A valid book record is required for every borrowed item.", rule="BR-09")

    outstanding = selectors.member_outstanding_copies(member.pk)
    total_requested = sum(requested.values())
    if outstanding + total_requested > MAX_OUTSTANDING_COPIES:
        raise BusinessRuleError(
            f"{member.name} has {outstanding} outstanding "
            f"cop{'y' if outstanding == 1 else 'ies'}; borrowing {total_requested} more would exceed "
            f"the limit of {MAX_OUTSTANDING_COPIES}.",
            rule="BR-12",
        )

    for book_id, quantity in requested.items():
        book = books[book_id]
        available = book.total_quantity - selectors.book_outstanding_quantity(book_id)
        if quantity > available:
            raise BusinessRuleError(
                f"Only {available} cop{'y' if available == 1 else 'ies'} of “{book.title}” "
                f"{'is' if available == 1 else 'are'} available; {quantity} requested.",
                rule="BR-05",
            )

    borrowing_date = timezone.localdate()
    loan = BorrowingTransaction.objects.create(
        member=member,
        processed_by=librarian,
        borrowing_date=borrowing_date,
        due_date=borrowing_date + timedelta(days=LOAN_PERIOD_DAYS),
        status=BorrowingTransaction.Status.ACTIVE,
    )
    BorrowingItem.objects.bulk_create(
        BorrowingItem(transaction=loan, book_id=book_id, borrowed_quantity=quantity)
        for book_id, quantity in requested.items()
    )
    return loan


@transaction.atomic
def process_return(
    *, transaction_id: int, librarian: Librarian, items: list[tuple[int, int]]
) -> ReturnTransaction:
    """Record a full or partial return; `items` are (borrowing_item_id, quantity) pairs."""
    try:
        loan = BorrowingTransaction.objects.select_for_update().get(pk=transaction_id)
    except BorrowingTransaction.DoesNotExist as exc:
        raise BusinessRuleError("The borrowing transaction being returned was not found.") from exc
    if not loan.is_open:
        raise BusinessRuleError("All copies on this borrowing transaction have already been returned.")

    returning = _merge_quantities(items)
    if not returning:
        raise BusinessRuleError("Enter the quantity being returned for at least one book.")

    loan_items = {
        item.pk: item
        for item in selectors.annotate_item_outstanding(
            BorrowingItem.objects.select_related("book").filter(transaction=loan)
        )
    }
    for item_id, quantity in returning.items():
        item = loan_items.get(item_id)
        if item is None:
            raise BusinessRuleError("A returned book does not belong to this borrowing transaction.")
        if quantity > item.outstanding_quantity:
            raise BusinessRuleError(
                f"Cannot return {quantity} cop{'y' if quantity == 1 else 'ies'} of “{item.book.title}”; "
                f"only {item.outstanding_quantity} outstanding.",
                rule="BR-11",
            )

    return_transaction = ReturnTransaction.objects.create(
        borrowing_transaction=loan, processed_by=librarian, return_date=timezone.now()
    )
    ReturnItem.objects.bulk_create(
        ReturnItem(return_transaction=return_transaction, borrowing_item_id=item_id, returned_quantity=quantity)
        for item_id, quantity in returning.items()
    )

    remaining = sum(item.outstanding_quantity for item in loan_items.values()) - sum(returning.values())
    loan.status = (
        BorrowingTransaction.Status.RETURNED if remaining == 0
        else BorrowingTransaction.Status.PARTIALLY_RETURNED
    )
    loan.save(update_fields=["status"])
    return return_transaction
