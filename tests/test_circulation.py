from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.catalog.selectors import get_book_with_availability
from apps.circulation import selectors, services
from apps.circulation.models import BorrowingTransaction, ReturnItem, ReturnTransaction
from apps.common.exceptions import BusinessRuleError


def available(book) -> int:
    return get_book_with_availability(book.pk).available_quantity


@pytest.mark.django_db
def test_ac05_ac06_ac07_librarian_borrows_multiple_books(librarian_client, member, make_book):
    book_a, book_b = make_book("A", total_quantity=3), make_book("B", total_quantity=2)
    response = librarian_client.post(
        reverse("circulation:borrow", args=[member.pk]),
        {
            "form-TOTAL_FORMS": "5", "form-INITIAL_FORMS": "0",
            "form-0-book": book_a.pk, "form-0-quantity": "2",
            "form-1-book": book_b.pk, "form-1-quantity": "1",
        },
    )
    assert response.status_code == 302
    loan = BorrowingTransaction.objects.get()
    assert loan.status == "ACTIVE"
    assert loan.member == member
    assert loan.borrowing_date == timezone.localdate()
    assert loan.due_date - loan.borrowing_date == timedelta(days=14)
    assert {(i.book_id, i.borrowed_quantity) for i in loan.items.all()} == {(book_a.pk, 2), (book_b.pk, 1)}
    assert (available(book_a), available(book_b)) == (1, 1)


@pytest.mark.django_db
def test_ac08_borrowing_more_than_available_is_rejected(member, librarian, make_book):
    book = make_book(total_quantity=1)
    with pytest.raises(BusinessRuleError) as exc:
        services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    assert exc.value.rule == "BR-05"
    assert not BorrowingTransaction.objects.exists()
    assert available(book) == 1


@pytest.mark.django_db
def test_ac13_five_copy_limit_across_transactions(member, librarian, make_book):
    book = make_book(total_quantity=10)
    services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 3)])
    services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    with pytest.raises(BusinessRuleError) as exc:
        services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    assert exc.value.rule == "BR-12"
    assert selectors.member_outstanding_copies(member.pk) == 5


@pytest.mark.django_db
def test_returned_copies_free_up_member_limit(member, librarian, make_book):
    book = make_book(total_quantity=10)
    loan = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 5)])
    services.process_return(transaction_id=loan.pk, librarian=librarian, items=[(loan.items.get().pk, 2)])
    services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    assert selectors.member_outstanding_copies(member.pk) == 5


@pytest.mark.django_db
def test_ac09_partial_then_full_return_updates_stock_and_status(librarian_client, member, librarian, make_book):
    book = make_book(total_quantity=3)
    loan = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 3)])
    item = loan.items.get()
    url = reverse("circulation:return", args=[loan.pk])

    librarian_client.post(url, {f"item_{item.pk}": "1"})
    loan.refresh_from_db()
    assert loan.status == "PARTIALLY_RETURNED"
    assert available(book) == 1

    librarian_client.post(url, {f"item_{item.pk}": "2"})
    loan.refresh_from_db()
    assert loan.status == "RETURNED"
    assert available(book) == 3
    assert ReturnTransaction.objects.filter(borrowing_transaction=loan).count() == 2
    assert all(r.return_date and r.processed_by == librarian for r in ReturnTransaction.objects.all())


@pytest.mark.django_db
def test_ac10_cannot_return_more_than_outstanding(member, librarian, make_book):
    book = make_book(total_quantity=3)
    loan = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])
    item = loan.items.get()
    services.process_return(transaction_id=loan.pk, librarian=librarian, items=[(item.pk, 1)])
    with pytest.raises(BusinessRuleError) as exc:
        services.process_return(transaction_id=loan.pk, librarian=librarian, items=[(item.pk, 2)])
    assert exc.value.rule == "BR-11"
    assert ReturnItem.objects.count() == 1


@pytest.mark.django_db
def test_return_rejects_items_from_other_loans(member, librarian, make_book):
    book = make_book(total_quantity=5)
    loan_a = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    loan_b = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    with pytest.raises(BusinessRuleError):
        services.process_return(
            transaction_id=loan_a.pk, librarian=librarian, items=[(loan_b.items.get().pk, 1)]
        )


@pytest.mark.django_db
def test_fully_returned_loan_cannot_be_returned_again(member, librarian, make_book):
    book = make_book()
    loan = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    item = loan.items.get()
    services.process_return(transaction_id=loan.pk, librarian=librarian, items=[(item.pk, 1)])
    with pytest.raises(BusinessRuleError):
        services.process_return(transaction_id=loan.pk, librarian=librarian, items=[(item.pk, 1)])


@pytest.mark.django_db
def test_overdue_is_derived_from_due_date_and_outstanding(member, librarian, make_book):
    book = make_book(total_quantity=5)
    overdue = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    returned = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    services.process_return(
        transaction_id=returned.pk, librarian=librarian, items=[(returned.items.get().pk, 1)]
    )
    past = timezone.localdate() - timedelta(days=20)
    BorrowingTransaction.objects.filter(pk__in=[overdue.pk, returned.pk]).update(
        borrowing_date=past, due_date=past + timedelta(days=14)
    )
    assert [t.pk for t in selectors.overdue_transactions()] == [overdue.pk]


@pytest.mark.django_db
def test_ac11_member_views_only_own_loans_and_history(member_client, member, make_member, librarian, make_book):
    book = make_book(total_quantity=5)
    other = make_member("Other")
    mine = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 1)])
    services.borrow_books(member_id=other.pk, librarian=librarian, items=[(book.pk, 1)])
    services.process_return(transaction_id=mine.pk, librarian=librarian, items=[(mine.items.get().pk, 1)])
    current = services.borrow_books(member_id=member.pk, librarian=librarian, items=[(book.pk, 2)])

    active = member_client.get(reverse("circulation:my_loans")).context["loans"]
    assert [t.pk for t in active] == [current.pk]
    assert active[0].due_date == current.due_date

    history = member_client.get(reverse("circulation:my_history")).context["loans"]
    assert {t.pk for t in history} == {mine.pk, current.pk}
