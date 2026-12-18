import pytest
from django.urls import reverse

from apps.catalog import selectors, services
from apps.catalog.models import Book
from apps.circulation.services import borrow_books, process_return
from apps.common.exceptions import BusinessRuleError


@pytest.mark.django_db
def test_ac01_visitor_searches_by_title_author_isbn_and_category(client, make_book):
    make_book("Clean Code", author="Robert Martin", isbn="9780132350884", category="Software")
    make_book("Dune", author="Frank Herbert", category="Fiction")

    for query in ["clean", "martin", "9780132350884"]:
        response = client.get(reverse("catalog:search"), {"q": query})
        assert response.status_code == 200
        assert [b.title for b in response.context["books"]] == ["Clean Code"]

    response = client.get(reverse("catalog:search"), {"category": "Fiction"})
    assert [b.title for b in response.context["books"]] == ["Dune"]


@pytest.mark.django_db
def test_fr03_book_detail_shows_availability(client, make_book):
    book = make_book(total_quantity=4)
    response = client.get(reverse("catalog:detail", args=[book.pk]))
    assert response.status_code == 200
    assert response.context["book"].available_quantity == 4


@pytest.mark.django_db
def test_available_quantity_formula(make_book, member, librarian):
    book = make_book(total_quantity=5)
    loan = borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 3)])
    process_return(transaction_id=loan.pk, librarian=librarian, items=[(loan.items.get().pk, 1)])
    book = selectors.get_book_with_availability(book.pk)
    assert book.outstanding_quantity == 2
    assert book.available_quantity == 3


@pytest.mark.django_db
def test_librarian_adds_and_updates_book(librarian_client):
    response = librarian_client.post(
        reverse("catalog:add"),
        {"title": "Dune", "author": "Frank Herbert", "isbn": "978-0-441-17271-9",
         "category": "Fiction", "total_quantity": 2},
    )
    assert response.status_code == 302
    book = Book.objects.get()
    assert book.isbn == "9780441172719"

    librarian_client.post(
        reverse("catalog:edit", args=[book.pk]),
        {"title": "Dune", "author": "Frank Herbert", "isbn": "", "category": "Sci-Fi", "total_quantity": 6},
    )
    book.refresh_from_db()
    assert (book.category, book.total_quantity, book.isbn) == ("Sci-Fi", 6, None)


@pytest.mark.django_db
def test_isbn_unique_when_provided(librarian_client, make_book):
    make_book(isbn="9780132350884")
    make_book("No ISBN 1")
    make_book("No ISBN 2")
    response = librarian_client.post(
        reverse("catalog:add"),
        {"title": "Dup", "author": "X", "isbn": "9780132350884", "category": "Y", "total_quantity": 1},
    )
    assert response.status_code == 200
    assert "isbn" in response.context["form"].errors


@pytest.mark.django_db
def test_total_quantity_cannot_drop_below_outstanding(make_book, member, librarian):
    book = make_book(total_quantity=3)
    borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    with pytest.raises(BusinessRuleError) as exc:
        services.update_book(book.pk, total_quantity=1)
    assert exc.value.rule == "BR-06"
    services.update_book(book.pk, total_quantity=2)


@pytest.mark.django_db
def test_br14_book_with_outstanding_copies_cannot_be_removed(make_book, member, librarian):
    book = make_book()
    borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    with pytest.raises(BusinessRuleError) as exc:
        services.remove_book(book.pk)
    assert exc.value.rule == "BR-14"
    assert Book.objects.filter(pk=book.pk).exists()


@pytest.mark.django_db
def test_br14_book_with_returned_history_is_retained(make_book, member, librarian):
    book = make_book()
    loan = borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    process_return(transaction_id=loan.pk, librarian=librarian, items=[(loan.items.get().pk, 1)])
    with pytest.raises(BusinessRuleError) as exc:
        services.remove_book(book.pk)
    assert exc.value.rule == "BR-14"
    assert Book.objects.filter(pk=book.pk).exists()


@pytest.mark.django_db
def test_unborrowed_book_can_be_removed(librarian_client, make_book):
    book = make_book()
    response = librarian_client.post(reverse("catalog:remove", args=[book.pk]))
    assert response.status_code == 302
    assert not Book.objects.exists()
