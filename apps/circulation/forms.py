from django import forms

from apps.catalog.selectors import books_with_availability
from apps.common.forms import BootstrapFormMixin

from .constants import MAX_OUTSTANDING_COPIES


class BookChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, book):
        isbn = f" · ISBN {book.isbn}" if book.isbn else ""
        return f"{book.title} — {book.author}{isbn} ({book.available_quantity} available)"


class BorrowLineForm(BootstrapFormMixin, forms.Form):
    book = BookChoiceField(queryset=None, required=False, empty_label="— Select a book —")
    quantity = forms.IntegerField(
        min_value=1,
        max_value=MAX_OUTSTANDING_COPIES,
        required=False,
        widget=forms.NumberInput(attrs={"placeholder": "Qty"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["book"].queryset = books_with_availability().filter(available_quantity__gt=0)

    def clean(self):
        cleaned = super().clean()
        book, quantity = cleaned.get("book"), cleaned.get("quantity")
        if book and not quantity:
            self.add_error("quantity", "Enter a quantity for this book.")
        if quantity and not book:
            self.add_error("book", "Select a book for this quantity.")
        return cleaned


class BaseBorrowFormSet(forms.BaseFormSet):
    def lines(self) -> list[tuple[int, int]]:
        return [
            (form.cleaned_data["book"].pk, form.cleaned_data["quantity"])
            for form in self.forms
            if form.cleaned_data.get("book")
        ]

    def clean(self):
        if any(self.errors):
            return
        if not self.lines():
            raise forms.ValidationError("Select at least one book and quantity to borrow.")


BorrowFormSet = forms.formset_factory(
    BorrowLineForm, formset=BaseBorrowFormSet, extra=MAX_OUTSTANDING_COPIES, max_num=MAX_OUTSTANDING_COPIES
)


class ReturnForm(BootstrapFormMixin, forms.Form):
    """One quantity field per borrowing item that still has outstanding copies."""

    def __init__(self, *args, items, **kwargs):
        super().__init__(*args, **kwargs)
        self.items = [item for item in items if item.outstanding_quantity > 0]
        for item in self.items:
            self.fields[f"item_{item.pk}"] = forms.IntegerField(
                label=item.book.title,
                min_value=0,
                max_value=item.outstanding_quantity,
                initial=0,
                help_text=f"{item.outstanding_quantity} of {item.borrowed_quantity} outstanding",
                widget=forms.NumberInput(attrs={"class": "form-control"}),
            )

    def lines(self) -> list[tuple[int, int]]:
        return [(item.pk, self.cleaned_data[f"item_{item.pk}"]) for item in self.items]

    def rows(self):
        return [(item, self[f"item_{item.pk}"]) for item in self.items]

    def clean(self):
        cleaned = super().clean()
        if not self.errors and not any(quantity for _, quantity in self.lines()):
            raise forms.ValidationError("Enter the quantity being returned for at least one book.")
        return cleaned


class MemberLookupForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(required=False, label="Find member by name, email, phone, or username")
