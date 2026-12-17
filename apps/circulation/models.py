"""Circulation module (tables borrowing_transactions, borrowing_items, return_transactions, return_items).

Inventory is quantity-based: available and outstanding quantities are derived from
these records (see selectors), never stored.
"""

from django.db import models


class BorrowingTransaction(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PARTIALLY_RETURNED = "PARTIALLY_RETURNED", "Partially returned"
        RETURNED = "RETURNED", "Returned"

    OPEN_STATUSES = (Status.ACTIVE, Status.PARTIALLY_RETURNED)

    member = models.ForeignKey(
        "membership.Member", on_delete=models.PROTECT, related_name="borrowing_transactions"
    )
    processed_by = models.ForeignKey(
        "accounts.Librarian", on_delete=models.PROTECT, related_name="processed_borrowings"
    )
    borrowing_date = models.DateField()
    due_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )

    class Meta:
        db_table = "borrowing_transactions"
        ordering = ["-borrowing_date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["ACTIVE", "PARTIALLY_RETURNED", "RETURNED"]),
                name="borrowing_transactions_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(due_date__gte=models.F("borrowing_date")),
                name="borrowing_transactions_due_after_borrow",
            ),
        ]

    def __str__(self) -> str:
        return f"Loan #{self.pk} — {self.member}"

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN_STATUSES


class BorrowingItem(models.Model):
    transaction = models.ForeignKey(
        BorrowingTransaction, on_delete=models.PROTECT, related_name="items"
    )
    book = models.ForeignKey(
        "catalog.Book", on_delete=models.PROTECT, related_name="borrowing_items"
    )
    borrowed_quantity = models.PositiveIntegerField()

    class Meta:
        db_table = "borrowing_items"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["transaction", "book"], name="borrowing_items_unique_book_per_transaction"
            ),
            models.CheckConstraint(
                condition=models.Q(borrowed_quantity__gt=0),
                name="borrowing_items_borrowed_quantity_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.borrowed_quantity} × {self.book}"


class ReturnTransaction(models.Model):
    borrowing_transaction = models.ForeignKey(
        BorrowingTransaction, on_delete=models.PROTECT, related_name="returns"
    )
    processed_by = models.ForeignKey(
        "accounts.Librarian", on_delete=models.PROTECT, related_name="processed_returns"
    )
    return_date = models.DateTimeField()

    class Meta:
        db_table = "return_transactions"
        ordering = ["return_date", "id"]

    def __str__(self) -> str:
        return f"Return #{self.pk} for loan #{self.borrowing_transaction_id}"


class ReturnItem(models.Model):
    return_transaction = models.ForeignKey(
        ReturnTransaction, on_delete=models.PROTECT, related_name="items"
    )
    borrowing_item = models.ForeignKey(
        BorrowingItem, on_delete=models.PROTECT, related_name="return_items"
    )
    returned_quantity = models.PositiveIntegerField()

    class Meta:
        db_table = "return_items"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(returned_quantity__gt=0),
                name="return_items_returned_quantity_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.returned_quantity} × {self.borrowing_item.book}"
