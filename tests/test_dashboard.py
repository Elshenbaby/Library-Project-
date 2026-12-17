from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.circulation.models import BorrowingTransaction
from apps.circulation.services import borrow_books
from apps.membership.services import submit_request


@pytest.mark.django_db
def test_fr34_to_fr38_dashboard_summary(librarian_client, librarian, member, make_member, make_book):
    book_a, book_b = make_book("A", total_quantity=4), make_book("B", total_quantity=2)
    other = make_member()
    loan = borrow_books(member_id=member.pk, librarian=librarian, items=[(book_a.pk, 2), (book_b.pk, 1)])
    borrow_books(member_id=other.pk, librarian=librarian, items=[(book_a.pk, 1)])
    past = timezone.localdate() - timedelta(days=30)
    BorrowingTransaction.objects.filter(pk=loan.pk).update(borrowing_date=past, due_date=past + timedelta(days=14))
    submit_request(name="Pending", email="pending@example.com", phone="0123456789")

    response = librarian_client.get(reverse("dashboard:index"))
    assert response.status_code == 200
    summary = response.context["summary"]
    assert (summary.book_titles, summary.total_copies) == (2, 6)
    assert (summary.outstanding_copies, summary.available_copies) == (4, 2)
    assert (summary.active_loans, summary.overdue_loans) == (2, 1)
    assert (summary.registered_members, summary.pending_requests) == (2, 1)
    assert [t.pk for t in response.context["overdue_loans"]] == [loan.pk]
