"""Membership business rules (FR-09–15, BR-02, BR-10, BR-13).

Account provisioning (handoff §14.2, agreed option): approving a request creates the
member profile and its MEMBER login account with a librarian-chosen temporary password.
"""

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Librarian, UserAccount
from apps.common.exceptions import BusinessRuleError

from .models import Member, MembershipRequest


def submit_request(*, name: str, email: str, phone: str) -> MembershipRequest:
    email = email.strip().lower()
    if Member.objects.filter(email__iexact=email).exists():
        raise BusinessRuleError("This email address already belongs to a member.")
    if MembershipRequest.objects.filter(
        email__iexact=email, status=MembershipRequest.Status.PENDING
    ).exists():
        raise BusinessRuleError("A pending membership request already exists for this email address.")
    return MembershipRequest.objects.create(name=name, email=email, phone=phone)


def _lock_pending(request_id: int) -> MembershipRequest:
    membership_request = MembershipRequest.objects.select_for_update().get(pk=request_id)
    if membership_request.status != MembershipRequest.Status.PENDING:
        raise BusinessRuleError(
            f"This request has already been {membership_request.get_status_display().lower()}."
        )
    return membership_request


@transaction.atomic
def approve_request(
    request_id: int, *, librarian: Librarian, username: str, temporary_password: str
) -> Member:
    membership_request = _lock_pending(request_id)
    if Member.objects.filter(email__iexact=membership_request.email).exists():
        raise BusinessRuleError("This email address already belongs to a member.")
    if UserAccount.objects.filter(username=username).exists():
        raise BusinessRuleError(f"The username “{username}” is already taken.")

    account = UserAccount.objects.create_user(
        username=username, password=temporary_password, role=UserAccount.Role.MEMBER
    )
    now = timezone.now()
    member = Member.objects.create(
        user_account=account,
        name=membership_request.name,
        email=membership_request.email,
        phone=membership_request.phone,
        status=Member.Status.ACTIVE,
        membership_date=timezone.localdate(now),
    )
    membership_request.status = MembershipRequest.Status.APPROVED
    membership_request.reviewed_at = now
    membership_request.reviewed_by = librarian
    membership_request.member = member
    membership_request.save()
    return member


@transaction.atomic
def reject_request(request_id: int, *, librarian: Librarian) -> MembershipRequest:
    membership_request = _lock_pending(request_id)
    membership_request.status = MembershipRequest.Status.REJECTED
    membership_request.reviewed_at = timezone.now()
    membership_request.reviewed_by = librarian
    membership_request.save()
    return membership_request


@transaction.atomic
def update_member(member_id: int, *, name: str, email: str, phone: str) -> Member:
    member = Member.objects.select_for_update().get(pk=member_id)
    email = email.strip().lower()
    if Member.objects.filter(email__iexact=email).exclude(pk=member.pk).exists():
        raise BusinessRuleError("This email address already belongs to another member.")
    member.name = name
    member.email = email
    member.phone = phone
    member.save()
    return member


@transaction.atomic
def set_member_status(member_id: int, status: str) -> Member:
    member = Member.objects.select_for_update().select_related("user_account").get(pk=member_id)
    member.status = status
    member.save(update_fields=["status"])
    account = member.user_account
    account.is_active = status == Member.Status.ACTIVE
    account.save(update_fields=["is_active"])
    return member


def deactivate_member(member_id: int) -> Member:
    return set_member_status(member_id, Member.Status.INACTIVE)


def reactivate_member(member_id: int) -> Member:
    return set_member_status(member_id, Member.Status.ACTIVE)
