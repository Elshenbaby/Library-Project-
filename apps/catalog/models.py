"""Catalog module: quantity-based book inventory (table books)."""

from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=255, db_index=True)
    author = models.CharField(max_length=255, db_index=True)
    isbn = models.CharField(max_length=17, unique=True, null=True, blank=True)
    category = models.CharField(max_length=100, db_index=True)
    total_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "books"
        ordering = ["title", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_quantity__gte=0),
                name="books_total_quantity_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return self.title
