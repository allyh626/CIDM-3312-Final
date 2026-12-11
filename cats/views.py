from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html

from .feed import FeedError, get_cats
from .forms import NoteForm
from .models import SavedCat
from .saving import AlreadySaved, SaveError, find_saved_cat, save_cat
from .search import (
    AGE_CHOICES,
    COAT_CHOICES,
    COLOR_CHOICES,
    DEFAULT_SORT,
    SEX_CHOICES,
    SORT_CHOICES,
    find_cat,
    parse_query,
    search_cats,
)
from .shelter import SHELTER

CATS_PER_PAGE = 24


def page_url(request, number):
    """The current address with only the page number changed, so other settings are kept."""
    query = request.GET.copy()
    query["page"] = number
    return f"?{query.urlencode()}"


def clamp_page(value, num_pages):
    """The page to show: invalid or missing means 1; out of range moves to the nearest end."""
    try:
        number = int(value)
    except TypeError, ValueError:
        return 1
    return min(max(number, 1), num_pages)


def saved_animal_ids(user):
    """The animal IDs the user has saved, for the "Saved" marker. Empty for visitors."""
    if not user.is_authenticated:
        return set()
    return set(user.saved_cats.values_list("cat__animal_id", flat=True))


def search(request):
    """The shelter's adoptable cats as photo cards, filtered and sorted from the address. Public."""
    query = parse_query(request.GET)
    try:
        cats = search_cats(get_cats(), query)
        error = None
    except FeedError as exc:
        cats = []
        error = str(exc)

    paginator = Paginator(cats, CATS_PER_PAGE)
    page = paginator.page(clamp_page(request.GET.get("page"), paginator.num_pages))
    page_links = [
        {"number": number, "url": page_url(request, number), "current": number == page.number}
        if isinstance(number, int)
        else {"number": None}
        for number in page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
    ]
    return render(
        request,
        "cats/search.html",
        {
            "feed_error": error,
            "saved_ids": saved_animal_ids(request.user),
            "shelter": SHELTER,
            "query": query,
            "sort_label": SORT_CHOICES[query.sort],
            # Clearing filters keeps the chosen sort, which isn't a filter.
            "clear_query": "" if query.sort == DEFAULT_SORT else f"?sort={query.sort}",
            "filters": [
                {"name": "age", "label": "Age", "choices": AGE_CHOICES, "selected": query.age},
                {"name": "sex", "label": "Sex", "choices": SEX_CHOICES, "selected": query.sex},
                {"name": "coat", "label": "Coat", "choices": COAT_CHOICES, "selected": query.coat},
                {
                    "name": "color",
                    "label": "Color",
                    "choices": COLOR_CHOICES,
                    "selected": query.color,
                },
            ],
            "sort_choices": SORT_CHOICES,
            "page": page,
            "page_links": page_links,
            "previous_url": page_url(request, page.number - 1) if page.has_previous() else None,
            "next_url": page_url(request, page.number + 1) if page.has_next() else None,
        },
    )


def cat_detail(request, animal_id):
    """One cat's page, read from the cached list. Public."""
    try:
        cat = find_cat(get_cats(), animal_id)
    except FeedError as exc:
        return render(request, "cats/detail.html", {"feed_error": str(exc)})
    if cat is None:
        # A friendly page with an honest status: the cat may have been adopted.
        # A user who saved it can still reach their saved copy and note.
        context = {"gone": True, "saved_cat": find_saved_cat(request.user, animal_id)}
        return render(request, "cats/detail.html", context, status=404)
    if cat.animal_id != animal_id:
        # A hand-typed link like /cats/a542376/: send it to the cat's real address.
        return redirect("cats:detail", cat.animal_id, permanent=True)
    context = {
        "cat": cat,
        "shelter": SHELTER,
        "saved_cat": find_saved_cat(request.user, cat.animal_id),
    }
    return render(request, "cats/detail.html", context)


def saved_cat_link(saved, text):
    """A message with a link to the user's saved copy of a cat."""
    return format_html(
        '{} <a href="{}" class="link font-medium">View your saved copy</a>',
        text,
        reverse("cats:saved-cat", args=[saved.pk]),
    )


@login_required
def save(request, animal_id):
    """Save a listed cat for the signed-in user, then return to the cat's page.

    The form posts here. A GET (for example after signing in from an old link)
    just goes back to the cat's page, where the Save button is.
    """
    if request.method != "POST":
        return redirect("cats:detail", animal_id)
    try:
        saved = save_cat(request.user, animal_id)
    except FeedError as exc:
        return render(request, "cats/detail.html", {"feed_error": str(exc)}, status=503)
    except AlreadySaved as exc:
        messages.info(request, saved_cat_link(exc.saved_cat, str(exc)))
        return redirect("cats:detail", exc.saved_cat.cat.animal_id)
    except SaveError as exc:
        messages.warning(request, str(exc))
        return redirect("cats:detail", animal_id)
    messages.success(request, saved_cat_link(saved, f"{saved.cat.name} was saved."))
    return redirect("cats:detail", saved.cat.animal_id)


def my_saved_cat(request, pk):
    """One of the signed-in user's saved cats. Anyone else's returns 404."""
    return get_object_or_404(SavedCat.objects.select_related("cat"), pk=pk, user=request.user)


@login_required
def saved_cat_detail(request, pk):
    """A saved cat's snapshot and its note, which the user can edit here."""
    saved = my_saved_cat(request, pk)
    if request.method == "POST":
        form = NoteForm(request.POST, instance=saved)
        if form.is_valid():
            form.save()
            messages.success(request, "Your note was saved.")
            return redirect("cats:saved-cat", saved.pk)
    else:
        form = NoteForm(instance=saved)
    return render(request, "cats/saved_cat.html", {"saved": saved, "cat": saved.cat, "form": form})


@login_required
def saved_cat_delete(request, pk):
    """Remove a saved cat after a confirmation step. The shared Cat row is kept."""
    saved = my_saved_cat(request, pk)
    if request.method == "POST":
        name = saved.cat.name
        saved.delete()
        messages.success(request, f"{name} was removed from your saved cats.")
        return redirect("cats:my-collections")
    return render(request, "cats/saved_cat_confirm_delete.html", {"saved": saved, "cat": saved.cat})


@login_required
def my_collections(request):
    """The "Saved Cats" view: every cat the user has saved, newest saves first."""
    saved_cats = request.user.saved_cats.select_related("cat")
    return render(request, "cats/my_collections.html", {"saved_cats": saved_cats})
