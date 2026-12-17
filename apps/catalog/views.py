"""Catalog routes: UC-01 Search and Browse Books, UC-02 Maintain Book Catalog."""

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import librarian_required
from apps.common.exceptions import BusinessRuleError

from . import selectors, services
from .forms import BookForm, BookSearchForm
from .models import Book


def _get_book(book_id: int) -> Book:
    try:
        return selectors.get_book_with_availability(book_id)
    except Book.DoesNotExist as exc:
        raise Http404("Book not found.") from exc


def search(request):
    form = BookSearchForm(request.GET or None, categories=selectors.list_categories())
    query = category = ""
    if form.is_valid():
        query = form.cleaned_data["q"]
        category = form.cleaned_data["category"]
    books = selectors.search_books(query=query, category=category)
    params = request.GET.copy()
    view = "list" if params.pop("view", ["shelf"])[-1] == "list" else "shelf"
    return render(
        request,
        "catalog/search.html",
        {
            "form": form,
            "books": books,
            "view": view,
            "filters_query": params.urlencode(),
            "is_filtered": bool(query or category),
        },
    )


def detail(request, book_id: int):
    return render(request, "catalog/detail.html", {"book": _get_book(book_id)})


@librarian_required
def manage(request):
    form = BookSearchForm(request.GET or None, categories=selectors.list_categories())
    query = category = ""
    if form.is_valid():
        query = form.cleaned_data["q"]
        category = form.cleaned_data["category"]
    books = selectors.search_books(query=query, category=category)
    return render(request, "catalog/manage.html", {"form": form, "books": books})


@librarian_required
def add(request):
    form = BookForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        book = services.add_book(**form.cleaned_data)
        messages.success(request, f"“{book.title}” was added to the catalog.")
        return redirect("catalog:manage")
    return render(request, "catalog/book_form.html", {"form": form, "is_new": True})


@librarian_required
def edit(request, book_id: int):
    book = _get_book(book_id)
    form = BookForm(request.POST or None, instance=book)
    if request.method == "POST" and form.is_valid():
        try:
            services.update_book(book.pk, **form.cleaned_data)
        except BusinessRuleError as exc:
            form.add_error("total_quantity", exc.message)
        else:
            messages.success(request, f"“{form.cleaned_data['title']}” was updated.")
            return redirect("catalog:manage")
    return render(request, "catalog/book_form.html", {"form": form, "book": book, "is_new": False})


@librarian_required
def confirm_remove(request, book_id: int):
    return render(request, "catalog/confirm_remove.html", {"book": _get_book(book_id)})


@librarian_required
@require_POST
def remove(request, book_id: int):
    book = _get_book(book_id)
    try:
        services.remove_book(book.pk)
    except BusinessRuleError as exc:
        messages.error(request, exc.message)
        return redirect("catalog:manage")
    messages.success(request, f"“{book.title}” was removed from the catalog.")
    return redirect("catalog:manage")
