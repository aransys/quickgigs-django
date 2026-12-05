"""Role-based access helpers for views.

Templates hide buttons a user's role can't use, but the server must enforce
it too: otherwise anyone can just type the URL.
"""

from __future__ import annotations

from functools import wraps

from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect

from .models import UserProfile

_ROLE_MESSAGES = {
    UserProfile.Role.EMPLOYER: "Only employer accounts can do that.",
    UserProfile.Role.FREELANCER: "Only freelancer accounts can do that.",
}


def _role_denied_response(request, role: str):
    """Return a redirect if ``request.user`` lacks ``role``, else ``None``."""
    profile = getattr(request.user, "userprofile", None)
    if profile is None or not profile.has_chosen_role:
        messages.info(request, "Choose whether you're an employer or a freelancer first.")
        return redirect("accounts:choose_role")
    if profile.user_type != role:
        messages.error(request, _ROLE_MESSAGES[role])
        return redirect("gigs:gig_list")
    return None


def role_required(role: str):
    """Function-view decorator. Use *after* ``@login_required``."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            denied = _role_denied_response(request, role)
            return denied or view(request, *args, **kwargs)

        return wrapper

    return decorator


class RoleRequiredMixin(AccessMixin):
    """Class-view mixin. Put it after ``LoginRequiredMixin`` and set ``required_role``."""

    required_role: str = ""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        denied = _role_denied_response(request, self.required_role)
        return denied or super().dispatch(request, *args, **kwargs)
