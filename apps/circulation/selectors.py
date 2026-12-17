"""Circulation data access and derived quantities (handoff §6 and §14.1).

Available quantity = total_quantity − Σ(borrowed_quantity − returned_quantity) for the book.
Member outstanding copies = Σ(borrowed_quantity − returned_quantity) across the member's items.
"""

from datetime import date

from django.db.models import F, IntegerField, OuterRef, Prefetch, QuerySet, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import BorrowingItem, BorrowingTransaction, ReturnItem, ReturnTransaction


def _sum_subquery(queryset: QuerySet, group_field: str, sum_field: str):
    return Coalesce(
        Subquery(
            queryset.order_by().values(group_field).annotate(total=Sum(sum_field)).values("total")[:1],
            output_field=IntegerField(),
        ),
        Value(0),
    )


def annotate_book_outstanding(books: QuerySet) -> QuerySet:
    borrowed = _sum_subquery(
        BorrowingItem.objects.filter(book=OuterRef("pk")), "book", "borrowed_quantity"
    )
    returned = _sum_subquery(
        ReturnItem.objects.filter(borrowing_item__book=OuterRef("pk")),
        "borrowing_item__book",
        "returned_quantity",
    )
    return books.annotate(outstanding_quantity=borrowed - returned)


def book_outstanding_quantity(book_id: int) -> int:
    borrowed = BorrowingItem.objects.filter(book_id=book_id).aggregate(
        total=Coalesce(Sum("borrowed_quantity"), 0)
    )["total"]
    returned = ReturnItem.objects.filter(borrowing_item__book_id=book_id).aggregate(
        total=Coalesce(Sum("returned_quantity"), 0)
    )["total"]
    return borrowed - returned


def member_outstanding_copies(member_id: int) -> int:
    borrowed = BorrowingItem.objects.filter(transaction__member_id=member_id).aggregate(
        total=Coalesce(Sum("borrowed_quantity"), 0)
    )["total"]
    returned = ReturnItem.objects.filter(
        borrowing_item__transaction__member_id=member_id
    ).aggregate(total=Coalesce(Sum("returned_quantity"), 0))["total"]
    return borrowed - returned


def annotate_item_outstanding(items: QuerySet) -> QuerySet:
    returned = _sum_subquery(
        ReturnItem.objects.filter(borrowing_item=OuterRef("pk")),
        "borrowing_item",
        "returned_quantity",
    )
    return items.annotate(returned_quantity=returned).annotate(
        outstanding_quantity=F("borrowed_quantity") - F("returned_quantity")
    )


def annotate_transaction_outstanding(transactions: QuerySet) -> QuerySet:
    borrowed = _sum_subquery(
        BorrowingItem.objects.filter(transaction=OuterRef("pk")), "transaction", "borrowed_quantity"
    )
    returned = _sum_subquery(
        ReturnItem.objects.filter(borrowing_item__transaction=OuterRef("pk")),
        "borrowing_item__transaction",
        "returned_quantity",
    )
    return transactions.annotate(outstanding_quantity=borrowed - returned)


def _with_details(transactions: QuerySet) -> QuerySet:
    items = annotate_item_outstanding(BorrowingItem.objects.select_related("book"))
    returns = ReturnTransaction.objects.select_related("processed_by").prefetch_related(
        Prefetch("items", queryset=ReturnItem.objects.select_related("borrowing_item__book"))
    )
    return annotate_transaction_outstanding(
        transactions.select_related("member", "processed_by")
    ).prefetch_related(Prefetch("items", queryset=items), Prefetch("returns", queryset=returns))


def get_transaction(transaction_id: int) -> BorrowingTransaction:
    return _with_details(BorrowingTransaction.objects.all()).get(pk=transaction_id)


def all_transactions() -> QuerySet[BorrowingTransaction]:
    return _with_details(BorrowingTransaction.objects.all())


def member_transactions(member_id: int) -> QuerySet[BorrowingTransaction]:
    """Full borrowing history for one member (FR-28, FR-32)."""
    return _with_details(BorrowingTransaction.objects.filter(member_id=member_id))


def member_active_loans(member_id: int) -> QuerySet[BorrowingTransaction]:
    """Loans with outstanding copies for one member (FR-30, FR-31)."""
    return member_transactions(member_id).filter(status__in=BorrowingTransaction.OPEN_STATUSES)


def open_transactions() -> QuerySet[BorrowingTransaction]:
    """Active borrowing transactions: any transaction with copies still outstanding (FR-36)."""
    return _with_details(
        BorrowingTransaction.objects.filter(status__in=BorrowingTransaction.OPEN_STATUSES)
    ).order_by("due_date", "id")


def overdue_transactions(today: date | None = None) -> QuerySet[BorrowingTransaction]:
    """Overdue is derived, not stored: due date passed and copies still outstanding (FR-38)."""
    today = today or timezone.localdate()
    return open_transactions().filter(due_date__lt=today)
