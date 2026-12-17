"""Circulation routes: UC-06 Manage Circulation (librarian) and UC-07 View Borrowing Information (member)."""

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.decorators import librarian_required, member_required
from apps.common.exceptions import BusinessRuleError
from apps.membership.models import Member
from apps.membership.selectors import search_members

from . import selectors, services
from .constants import MAX_OUTSTANDING_COPIES
from .forms import BorrowFormSet, MemberLookupForm, ReturnForm
from .models import BorrowingTransaction


def _get_loan(transaction_id: int) -> BorrowingTransaction:
    try:
        return selectors.get_transaction(transaction_id)
    except BorrowingTransaction.DoesNotExist as exc:
        raise Http404("Borrowing transaction not found.") from exc


@librarian_required
def loan_list(request):
    show = request.GET.get("show", "active")
    if show == "overdue":
        loans = selectors.overdue_transactions()
    elif show == "all":
        loans = selectors.all_transactions()
    else:
        show = "active"
        loans = selectors.open_transactions()
    return render(
        request,
        "circulation/loan_list.html",
        {"loans": loans, "show": show, "today": timezone.localdate()},
    )


@librarian_required
def loan_detail(request, transaction_id: int):
    return render(
        request,
        "circulation/loan_detail.html",
        {"loan": _get_loan(transaction_id), "today": timezone.localdate()},
    )


@librarian_required
def borrow_select_member(request):
    form = MemberLookupForm(request.GET or None)
    members = []
    if form.is_valid() and form.cleaned_data["q"]:
        members = search_members(query=form.cleaned_data["q"])[:25]
    return render(request, "circulation/borrow_select_member.html", {"form": form, "members": members})


@librarian_required
def borrow(request, member_id: int):
    member = get_object_or_404(Member.objects.select_related("user_account"), pk=member_id)
    outstanding = selectors.member_outstanding_copies(member.pk)
    formset = BorrowFormSet(request.POST or None)
    if request.method == "POST" and formset.is_valid():
        try:
            loan = services.borrow_books(
                member_id=member.pk, librarian=request.user.librarian, items=formset.lines()
            )
        except BusinessRuleError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(
                request, f"Borrowing recorded for {member.name}. Due date: {loan.due_date:%d %b %Y}."
            )
            return redirect("circulation:loan_detail", transaction_id=loan.pk)
    return render(
        request,
        "circulation/borrow.html",
        {
            "member": member,
            "formset": formset,
            "outstanding": outstanding,
            "remaining_allowance": max(MAX_OUTSTANDING_COPIES - outstanding, 0),
            "max_copies": MAX_OUTSTANDING_COPIES,
        },
    )


@librarian_required
def process_return(request, transaction_id: int):
    loan = _get_loan(transaction_id)
    if not loan.is_open:
        messages.info(request, "All copies on this loan have already been returned.")
        return redirect("circulation:loan_detail", transaction_id=loan.pk)
    form = ReturnForm(request.POST or None, items=loan.items.all())
    if request.method == "POST" and form.is_valid():
        try:
            services.process_return(
                transaction_id=loan.pk, librarian=request.user.librarian, items=form.lines()
            )
        except BusinessRuleError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Return recorded.")
            return redirect("circulation:loan_detail", transaction_id=loan.pk)
    return render(request, "circulation/return.html", {"loan": loan, "form": form})


@member_required
def my_loans(request):
    member = request.user.member
    return render(
        request,
        "circulation/my_loans.html",
        {
            "member": member,
            "loans": selectors.member_active_loans(member.pk),
            "outstanding": selectors.member_outstanding_copies(member.pk),
            "max_copies": MAX_OUTSTANDING_COPIES,
            "today": timezone.localdate(),
        },
    )


@member_required
def my_history(request):
    member = request.user.member
    return render(
        request,
        "circulation/my_history.html",
        {
            "member": member,
            "loans": selectors.member_transactions(member.pk),
            "today": timezone.localdate(),
        },
    )
