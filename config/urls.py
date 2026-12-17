"""URL configuration for the Library Management System."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("membership/", include("apps.membership.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("", include("apps.circulation.urls")),
    path("", include("apps.common.urls")),
]
