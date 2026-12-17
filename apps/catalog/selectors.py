"""Catalog data access: search and availability (FR-01–03, FR-08)."""

from django.db.models import F, Q, QuerySet

from apps.circulation.selectors import annotate_book_outstanding

from .models import Book


def books_with_availability() -> QuerySet[Book]:
    return annotate_book_outstanding(Book.objects.all()).annotate(
        available_quantity=F("total_quantity") - F("outstanding_quantity")
    )


def search_books(query: str = "", category: str = "") -> QuerySet[Book]:
    books = books_with_availability()
    query = query.strip()
    if query:
        books = books.filter(
            Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query)
        )
    if category:
        books = books.filter(category__iexact=category)
    return books


def get_book_with_availability(book_id: int) -> Book:
    return books_with_availability().get(pk=book_id)


def list_categories() -> list[str]:
    return list(Book.objects.order_by("category").values_list("category", flat=True).distinct())
