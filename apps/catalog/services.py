"""Catalog business rules (FR-04–07, BR-06, BR-14)."""

from django.db import transaction

from apps.circulation.selectors import book_outstanding_quantity
from apps.common.exceptions import BusinessRuleError

from .models import Book


def add_book(*, title: str, author: str, isbn: str | None, category: str, total_quantity: int) -> Book:
    return Book.objects.create(
        title=title,
        author=author,
        isbn=isbn or None,
        category=category,
        total_quantity=total_quantity,
    )


@transaction.atomic
def update_book(book_id: int, **fields) -> Book:
    book = Book.objects.select_for_update().get(pk=book_id)
    new_total = fields.get("total_quantity", book.total_quantity)
    outstanding = book_outstanding_quantity(book.pk)
    if new_total < outstanding:
        raise BusinessRuleError(
            f"Total quantity cannot be lower than the {outstanding} copies currently on loan.",
            rule="BR-06",
        )
    if "isbn" in fields:
        fields["isbn"] = fields["isbn"] or None
    for name, value in fields.items():
        setattr(book, name, value)
    book.save()
    return book


@transaction.atomic
def remove_book(book_id: int) -> None:
    book = Book.objects.select_for_update().get(pk=book_id)
    if book_outstanding_quantity(book.pk) > 0:
        raise BusinessRuleError(
            "This book cannot be removed while any of its copies are outstanding.",
            rule="BR-14",
        )
    if book.borrowing_items.exists():
        raise BusinessRuleError(
            "This book has borrowing history, which must be retained; it cannot be removed.",
            rule="BR-14",
        )
    book.delete()
