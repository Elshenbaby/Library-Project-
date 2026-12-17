from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.urls import reverse, reverse_lazy

from .forms import LMSPasswordChangeForm, LoginForm


class LoginView(auth_views.LoginView):
    """Shared login for members (FR-29) and librarians (FR-33); redirects by role."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        user = self.request.user
        if user.is_librarian:
            return reverse("dashboard:index")
        if user.is_member:
            return reverse("circulation:my_loans")
        return reverse("common:home")


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy("common:home")


class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = LMSPasswordChangeForm
    success_url = reverse_lazy("common:home")

    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed.")
        return super().form_valid(form)
