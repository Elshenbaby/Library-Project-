from django.db.models import Q, QuerySet

from .models import Member, MembershipRequest


def pending_requests() -> QuerySet[MembershipRequest]:
    return MembershipRequest.objects.filter(status=MembershipRequest.Status.PENDING)


def search_members(query: str = "", status: str = "") -> QuerySet[Member]:
    members = Member.objects.select_related("user_account")
    query = query.strip()
    if query:
        members = members.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(user_account__username__icontains=query)
        )
    if status:
        members = members.filter(status=status)
    return members
