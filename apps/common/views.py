from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render

from apps.catalog.models import Book
from apps.catalog.selectors import books_with_availability


def health(request: HttpRequest) -> JsonResponse:
    """Liveness probe used by smoke tests and ops checks."""
    return JsonResponse({"status": "ok"})


def home(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "home.html",
        {"shelf_books": books_with_availability()[:18], "book_count": Book.objects.count()},
    )
