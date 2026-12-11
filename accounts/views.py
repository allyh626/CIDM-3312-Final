from django.conf import settings
from django.contrib.auth import REDIRECT_FIELD_NAME, login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LogoutView
from django.shortcuts import redirect, render, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request):
    """The 'next' address from the form or link, if it stays on this site; otherwise blank."""
    target = request.POST.get(REDIRECT_FIELD_NAME) or request.GET.get(REDIRECT_FIELD_NAME, "")
    if url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return ""


def signup(request):
    """Create an account with a username and password, then go where the visitor was headed."""
    next_url = safe_next(request)
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            # Signed in right away, so the new user can start saving.
            login(request, form.save())
            return redirect(next_url or resolve_url(settings.LOGIN_REDIRECT_URL))
    else:
        form = UserCreationForm()
    return render(request, "accounts/signup.html", {"form": form, "next": next_url})


class SignOutView(LogoutView):
    """Signing out is a POST (the nav's button). Opening the address directly asks first."""

    http_method_names = ["get", "post", "options"]

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return render(request, "registration/logout_confirm.html")
        return redirect(settings.LOGOUT_REDIRECT_URL)
