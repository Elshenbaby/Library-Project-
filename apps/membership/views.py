"""Membership routes: UC-03 Submit Membership Request, UC-04 Process Membership Request, UC-05 Manage Members."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import librarian_required
from apps.circulation.constants import MAX_OUTSTANDING_COPIES
from apps.circulation.selectors import member_outstanding_copies, member_transactions
from apps.common.exceptions import BusinessRuleError

from . import selectors, services
from .forms import ApproveRequestForm, MemberForm, MemberSearchForm, MembershipRequestForm
from .models import Member, MembershipRequest


def apply(request):
    form = MembershipRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.submit_request(**form.cleaned_data)
        except BusinessRuleError as exc:
            form.add_error(None, exc.message)
        else:
            return redirect("membership:apply_done")
    return render(request, "membership/apply.html", {"form": form})


def apply_done(request):
    return render(request, "membership/apply_done.html")


@librarian_required
def request_list(request):
    show = request.GET.get("show", "pending")
    requests = (
        MembershipRequest.objects.select_related("reviewed_by", "member").order_by("-submitted_at")
        if show == "all"
        else selectors.pending_requests()
    )
    return render(request, "membership/request_list.html", {"requests": requests, "show": show})


@librarian_required
def request_detail(request, request_id: int):
    membership_request = get_object_or_404(MembershipRequest, pk=request_id)
    form = ApproveRequestForm(
        request.POST or None,
        initial={"username": membership_request.email.split("@")[0]},
    )
    if request.method == "POST" and form.is_valid():
        try:
            member = services.approve_request(
                membership_request.pk,
                librarian=request.user.librarian,
                username=form.cleaned_data["username"],
                temporary_password=form.cleaned_data["temporary_password"],
            )
        except BusinessRuleError as exc:
            membership_request.refresh_from_db()
            if membership_request.status != MembershipRequest.Status.PENDING:
                messages.error(request, exc.message)
                return redirect("membership:request_detail", request_id=membership_request.pk)
            form.add_error(None, exc.message)
        else:
            messages.success(
                request,
                f"Request approved. {member.name} can now log in as “{member.user_account.username}” "
                "with the temporary password you set.",
            )
            return redirect("membership:member_detail", member_id=member.pk)
    return render(
        request,
        "membership/request_detail.html",
        {"membership_request": membership_request, "form": form},
    )


@librarian_required
@require_POST
def reject(request, request_id: int):
    membership_request = get_object_or_404(MembershipRequest, pk=request_id)
    try:
        services.reject_request(membership_request.pk, librarian=request.user.librarian)
    except BusinessRuleError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, f"The request from {membership_request.name} was rejected.")
    return redirect("membership:request_list")


@librarian_required
def member_list(request):
    form = MemberSearchForm(request.GET or None)
    query = status = ""
    if form.is_valid():
        query = form.cleaned_data["q"]
        status = form.cleaned_data["status"]
    members = selectors.search_members(query=query, status=status)
    return render(request, "membership/member_list.html", {"form": form, "members": members})


@librarian_required
def member_detail(request, member_id: int):
    member = get_object_or_404(Member.objects.select_related("user_account"), pk=member_id)
    form = MemberForm(request.POST or None, instance=member)
    if request.method == "POST" and form.is_valid():
        try:
            services.update_member(member.pk, **form.cleaned_data)
        except BusinessRuleError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, "Member information updated.")
            return redirect("membership:member_detail", member_id=member.pk)
    member.refresh_from_db()
    return render(
        request,
        "membership/member_detail.html",
        {
            "member": member,
            "form": form,
            "outstanding_copies": member_outstanding_copies(member.pk),
            "max_copies": MAX_OUTSTANDING_COPIES,
            "transactions": member_transactions(member.pk)[:10],
        },
    )


@librarian_required
@require_POST
def deactivate(request, member_id: int):
    member = services.deactivate_member(get_object_or_404(Member, pk=member_id).pk)
    messages.success(request, f"{member.name}'s membership was deactivated.")
    return redirect("membership:member_detail", member_id=member.pk)


@librarian_required
@require_POST
def reactivate(request, member_id: int):
    member = services.reactivate_member(get_object_or_404(Member, pk=member_id).pk)
    messages.success(request, f"{member.name}'s membership was reactivated.")
    return redirect("membership:member_detail", member_id=member.pk)
