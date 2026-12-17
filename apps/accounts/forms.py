from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm

from apps.common.forms import BootstrapFormMixin


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class LMSPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass
