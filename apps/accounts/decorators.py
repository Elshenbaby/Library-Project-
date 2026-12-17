"""Access control for protected routes (NFR-01, NFR-03, AC-12)."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def _role_required(check):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not check(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


librarian_required = _role_required(lambda u: u.is_librarian and hasattr(u, "librarian"))
member_required = _role_required(lambda u: u.is_member and hasattr(u, "member"))
