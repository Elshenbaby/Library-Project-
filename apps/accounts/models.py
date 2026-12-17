"""Custom user model for the Library Management System."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Project user with role STAFF / MEMBER / CLIENT.

    Login uses username (Django default). Email is required and unique for
    contact and future account recovery — not used as the login identifier.
    Integer primary keys via Django's BigAutoField default.
    """

    class Role(models.TextChoices):
        STAFF = "STAFF", "Staff"
        MEMBER = "MEMBER", "Member"
        CLIENT = "CLIENT", "Client"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
    )

    REQUIRED_FIELDS = ["email"]

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"
