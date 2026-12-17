"""Authentication module: user accounts and librarian profiles (tables user_accounts, librarians)."""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models, transaction


class UserAccountManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username: str, password: str | None, role: str, **extra):
        if not username:
            raise ValueError("A username is required.")
        user = self.model(username=self.model.normalize_username(username), role=role, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    @transaction.atomic
    def create_superuser(self, username: str, password: str | None = None, **extra):
        extra.setdefault("is_superuser", True)
        user = self.create_user(username, password, role=UserAccount.Role.LIBRARIAN, **extra)
        Librarian.objects.create(user_account=user, name=username)
        return user


class UserAccount(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        MEMBER = "MEMBER", "Member"
        LIBRARIAN = "LIBRARIAN", "Librarian"

    username = models.CharField(max_length=150, unique=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserAccountManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "user_accounts"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["MEMBER", "LIBRARIAN"]),
                name="user_accounts_role_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"

    @property
    def is_staff(self) -> bool:
        # Django admin access is limited to superusers; LMS librarian access uses `role`.
        return self.is_superuser

    @property
    def is_librarian(self) -> bool:
        return self.role == self.Role.LIBRARIAN

    @property
    def is_member(self) -> bool:
        return self.role == self.Role.MEMBER


class Librarian(models.Model):
    user_account = models.OneToOneField(
        UserAccount, on_delete=models.PROTECT, related_name="librarian"
    )
    name = models.CharField(max_length=150)

    class Meta:
        db_table = "librarians"

    def __str__(self) -> str:
        return self.name
