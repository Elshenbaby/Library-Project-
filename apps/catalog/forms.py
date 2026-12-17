import re

from django import forms

from apps.common.forms import BootstrapFormMixin

from .models import Book

ISBN_PATTERN = re.compile(r"\d{13}|\d{9}[\dX]")


class BookSearchForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        required=False,
        label="Title, author, or ISBN",
        widget=forms.TextInput(attrs={"placeholder": "Search by title, author, or ISBN"}),
    )
    category = forms.ChoiceField(required=False)

    def __init__(self, *args, categories: list[str] = (), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "All categories")] + [(c, c) for c in categories]


class BookForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title", "author", "isbn", "category", "total_quantity"]
        labels = {"isbn": "ISBN", "total_quantity": "Total quantity"}

    def clean_isbn(self):
        isbn = (self.cleaned_data.get("isbn") or "").replace("-", "").replace(" ", "").upper()
        if not isbn:
            return None
        if not ISBN_PATTERN.fullmatch(isbn):
            raise forms.ValidationError("Enter a valid 10- or 13-digit ISBN.")
        if isbn and Book.objects.filter(isbn=isbn).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("A book with this ISBN already exists.")
        return isbn

    def clean_title(self):
        return self.cleaned_data["title"].strip()

    def clean_author(self):
        return self.cleaned_data["author"].strip()

    def clean_category(self):
        return self.cleaned_data["category"].strip()
