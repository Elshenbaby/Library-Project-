from django.shortcuts import render
from django.utils import timezone

from apps.accounts.decorators import librarian_required
from apps.circulation.selectors import open_transactions, overdue_transactions
from apps.membership.selectors import pending_requests

from .selectors import dashboard_summary


@librarian_required
def index(request):
    return render(
        request,
        "dashboard/index.html",
        {
            "summary": dashboard_summary(),
            "overdue_loans": overdue_transactions()[:10],
            "active_loans": open_transactions()[:10],
            "pending_requests": pending_requests()[:10],
            "today": timezone.localdate(),
        },
    )
