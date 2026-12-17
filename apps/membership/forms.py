import re

from django import forms
from django.contrib.auth.password_validation import validate_password

from apps.accounts.models import UserAccount
from apps.common.forms import BootstrapFormMixin

from .models import Member

PHONE_PATTERN = re.compile(r"\+?[0-9][0-9 \-]{6,18}")


class ContactFieldsMixin:
    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Name is required.")
        return name

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not PHONE_PATTERN.fullmatch(phone):
            raise forms.ValidationError("Enter a valid phone number (digits, spaces, dashes, optional leading +).")
        return phone


class MembershipRequestForm(BootstrapFormMixin, ContactFieldsMixin, forms.Form):
    name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20)


class ApproveRequestForm(BootstrapFormMixin, forms.Form):
    username = forms.CharField(max_length=150)
    temporary_password = forms.CharField(
        widget=forms.PasswordInput(render_value=True),
        help_text="Give this password to the member in person; they can change it after logging in.",
    )

    def clean_username(self):
        username = UserAccount.normalize_username(self.cleaned_data["username"].strip())
        if UserAccount.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_temporary_password(self):
        password = self.cleaned_data["temporary_password"]
        validate_password(password)
        return password


class MemberForm(BootstrapFormMixin, ContactFieldsMixin, forms.ModelForm):
    class Meta:
        model = Member
        fields = ["name", "email", "phone"]

    def clean_email(self):
        email = super().clean_email()
        if Member.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email address already belongs to another member.")
        return email


class MemberSearchForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(required=False, label="Name, email, phone, or username")
    status = forms.ChoiceField(
        required=False, choices=[("", "All statuses")] + list(Member.Status.choices)
    )
