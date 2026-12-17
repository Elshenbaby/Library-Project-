from django.contrib import admin

from .models import Librarian, UserAccount


@admin.register(UserAccount)
class UserAccountAdmin(admin.ModelAdmin):
    list_display = ("username", "role", "is_active", "is_superuser", "created_at")
    list_filter = ("role", "is_active")
    search_fields = ("username",)
    readonly_fields = ("password", "last_login", "created_at")
    exclude = ("groups", "user_permissions")


@admin.register(Librarian)
class LibrarianAdmin(admin.ModelAdmin):
    list_display = ("name", "user_account")
    search_fields = ("name", "user_account__username")
