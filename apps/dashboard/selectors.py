"""UC-08 View Library Dashboard: read-only summary (FR-34–38)."""

from dataclasses import dataclass

from django.db.models import Sum
from django.db.models.functions import Coalesce

from apps.catalog.models import Book
from apps.circulation.selectors import open_transactions, overdue_transactions
from apps.membership.models import Member
from apps.membership.selectors import pending_requests


@dataclass(frozen=True)
class DashboardSummary:
    book_titles: int
    total_copies: int
    available_copies: int
    outstanding_copies: int
    active_loans: int
    overdue_loans: int
    registered_members: int
    active_members: int
    pending_requests: int


def dashboard_summary() -> DashboardSummary:
    total_copies = Book.objects.aggregate(total=Coalesce(Sum("total_quantity"), 0))["total"]
    open_loans = open_transactions()
    outstanding = sum(loan.outstanding_quantity for loan in open_loans)
    return DashboardSummary(
        book_titles=Book.objects.count(),
        total_copies=total_copies,
        available_copies=total_copies - outstanding,
        outstanding_copies=outstanding,
        active_loans=open_loans.count(),
        overdue_loans=overdue_transactions().count(),
        registered_members=Member.objects.count(),
        active_members=Member.objects.filter(status=Member.Status.ACTIVE).count(),
        pending_requests=pending_requests().count(),
    )
