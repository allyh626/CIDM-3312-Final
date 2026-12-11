from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from accounts.views import SignOutView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("cats.api_urls")),
    path("accounts/", include("accounts.urls")),
    # Only Django's sign-in and sign-out views (un-namespaced): password reset is out of scope.
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", SignOutView.as_view(), name="logout"),
    path("", include("cats.urls")),
]
