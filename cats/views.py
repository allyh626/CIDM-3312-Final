from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html

from .browsing import SORT_CHOICES as SAVED_SORT_CHOICES
from .browsing import (
    STATUS_CHOICES,
    SavedQuery,
    filter_saved_cats,
    parse_saved_query,
    saved_query_string,
)
from .checking import check_saved_cats
from .feed import FeedError, get_cats
from .forms import CollectionForm, NoteForm, SaveCatForm, SavedCatCollectionsForm
from .models import Collection, SavedCat
from .saving import COLLECTION_GONE, AlreadySaved, SaveError, find_saved_cat, save_cat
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
SAVED_CATS_PER_PAGE = 10
# The saved-cat list the user last looked at (which list, plus its filters, sort and page),
# so a saved cat's "Back" link returns to it.
LAST_SAVED_LIST = "last_saved_cats_list"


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


def page_links(page, url_for):
    """Links for a page's paging controls. url_for(number) gives each page's address."""
    numbers = page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
    return {
        "page_links": [
            {"number": number, "url": url_for(number), "current": number == page.number}
            if isinstance(number, int)
            else {"number": None}
            for number in numbers
        ],
        "previous_url": url_for(page.number - 1) if page.has_previous() else None,
        "next_url": url_for(page.number + 1) if page.has_next() else None,
    }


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
            **page_links(page, lambda number: page_url(request, number)),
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
    saved_cat = find_saved_cat(request.user, cat.animal_id)
    context = {"cat": cat, "shelter": SHELTER, "saved_cat": saved_cat}
    if request.user.is_authenticated and saved_cat is None:
        context["save_form"] = SaveCatForm(user=request.user)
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
    form = SaveCatForm(request.POST, user=request.user)
    if not form.is_valid():
        # Only a stale or tampered form gets here, e.g. a collection deleted in another tab.
        messages.warning(request, COLLECTION_GONE)
        return redirect("cats:detail", animal_id)
    try:
        saved = save_cat(request.user, animal_id, collections=form.cleaned_data["collections"])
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


def check_failed(user):
    """Check the user's saved cats against the shelter's list. True when the feed failed.

    A failure changes nothing: the pages then show the stored details with a message.
    """
    try:
        check_saved_cats(user)
    except FeedError:
        return True
    return False


def my_saved_cat(request, pk):
    """One of the signed-in user's saved cats. Anyone else's returns 404."""
    return get_object_or_404(SavedCat.objects.select_related("cat"), pk=pk, user=request.user)


@login_required
def saved_cat_detail(request, pk):
    """A saved cat's snapshot, its note and its collections, which the user can edit here.

    The page has two forms. The collections form posts a hidden form=collections, so
    saving one never changes the other.
    """
    saved = my_saved_cat(request, pk)
    note_form = NoteForm(instance=saved)
    collections_form = SavedCatCollectionsForm(saved_cat=saved)
    if request.method == "POST":
        if request.POST.get("form") == "collections":
            collections_form = SavedCatCollectionsForm(request.POST, saved_cat=saved)
            if collections_form.is_valid():
                collections_form.save()
                messages.success(request, "Your collections were updated.")
                return redirect("cats:saved-cat", saved.pk)
        else:
            note_form = NoteForm(request.POST, instance=saved)
            if note_form.is_valid():
                note_form.save()
                messages.success(request, "Your note was saved.")
                return redirect("cats:saved-cat", saved.pk)
    # Checked only when the page is shown, after any 404 for another user's saved cat.
    failed = check_failed(request.user)
    saved.cat.refresh_from_db()
    context = {
        "back": last_saved_list(request),
        "check_failed": failed,
        "saved": saved,
        "cat": saved.cat,
        "form": note_form,
        "collections_form": collections_form,
    }
    return render(request, "cats/saved_cat.html", context)


@login_required
def saved_cat_delete(request, pk):
    """Remove a saved cat after a confirmation step. The shared Cat row is kept."""
    saved = my_saved_cat(request, pk)
    if request.method == "POST":
        name = saved.cat.name
        saved.delete()
        messages.success(request, f"{name} was removed from your saved cats.")
        return redirect(last_saved_list(request)["url"])
    return render(request, "cats/saved_cat_confirm_delete.html", {"saved": saved, "cat": saved.cat})


def my_collection(request, pk):
    """One of the signed-in user's collections. Anyone else's returns 404."""
    return get_object_or_404(Collection, pk=pk, user=request.user)


def saved_list_url(collection_pk, query_string):
    """The address of Saved Cats, or of one collection, with a query string."""
    if collection_pk is None:
        url = reverse("cats:my-collections")
    else:
        url = reverse("cats:collection", args=[collection_pk])
    return f"{url}?{query_string}" if query_string else url


def last_saved_list(request):
    """Where a saved cat's "Back" link goes: the list the user last looked at, as they left it.

    Only the collection's pk is remembered, so a renamed collection shows its new name.
    If that collection has since been deleted, the link goes to Saved Cats instead,
    keeping the filters and sort but starting again at page 1.
    """
    remembered = request.session.get(LAST_SAVED_LIST) or {}
    collection_pk = remembered.get("collection")
    query_string = remembered.get("query", "")
    collection = None
    if collection_pk is not None:
        collection = request.user.collections.filter(pk=collection_pk).first()
        if collection is None:
            collection_pk = None
            query = parse_saved_query(QueryDict(query_string))
            query_string = saved_query_string(query)
    return {
        "url": saved_list_url(collection_pk, query_string),
        "label": collection.name if collection else "Saved Cats",
    }


@login_required
def my_collections(request, pk=None):
    """A list of saved cats: "Saved Cats" (every one) or, with pk, one collection's.

    Filtered by status and sorted from the address, 10 per page. The address shown is
    remembered for the saved cats' "Back" links.
    "Saved Cats" isn't a Collection, so it can't be renamed or deleted.
    """
    collection = my_collection(request, pk) if pk is not None else None
    failed = check_failed(request.user)
    query = parse_saved_query(request.GET)
    saved_cats = filter_saved_cats(
        (collection.saved_cats if collection else request.user.saved_cats).all(), query
    )
    paginator = Paginator(saved_cats, SAVED_CATS_PER_PAGE)
    page = paginator.page(clamp_page(request.GET.get("page"), paginator.num_pages))
    request.session[LAST_SAVED_LIST] = {
        "collection": pk,
        "query": saved_query_string(query, page.number),
    }

    def url_for(number):
        return saved_list_url(pk, saved_query_string(query, number))

    context = {
        "collection": collection,
        "collections": request.user.collections.all(),
        "all_count": request.user.saved_cats.count(),
        "list_count": (collection.saved_cats if collection else request.user.saved_cats).count(),
        "check_failed": failed,
        "query": query,
        "status_choices": STATUS_CHOICES,
        "sort_choices": SAVED_SORT_CHOICES,
        "status_label": STATUS_CHOICES.get(query.status, ""),
        "sort_label": SAVED_SORT_CHOICES[query.sort],
        # Clearing the filter keeps the chosen sort, which isn't a filter.
        "clear_url": saved_list_url(pk, saved_query_string(SavedQuery(sort=query.sort))),
        "page": page,
        **page_links(page, url_for),
    }
    return render(request, "cats/my_collections.html", context)


@login_required
def collection_new(request):
    """Create a named collection, then open it."""
    form = CollectionForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid() and (collection := form.save()):
        messages.success(request, f"Created the collection “{collection.name}”.")
        return redirect("cats:collection", collection.pk)
    return render(request, "cats/collection_form.html", {"form": form})


@login_required
def collection_edit(request, pk):
    """Rename one of the user's collections."""
    collection = my_collection(request, pk)
    form = CollectionForm(request.POST or None, instance=collection, user=request.user)
    if request.method == "POST" and form.is_valid() and form.save():
        messages.success(request, f"Renamed the collection to “{collection.name}”.")
        return redirect("cats:collection", collection.pk)
    return render(request, "cats/collection_form.html", {"form": form, "collection": collection})


@login_required
def collection_delete(request, pk):
    """Delete a collection after a confirmation step. Its cats stay in Saved Cats."""
    collection = my_collection(request, pk)
    if request.method == "POST":
        name = collection.name
        collection.delete()
        messages.success(
            request, f"Deleted the collection “{name}”. Its cats are still in Saved Cats."
        )
        return redirect("cats:my-collections")
    context = {"collection": collection, "cat_count": collection.saved_cats.count()}
    return render(request, "cats/collection_confirm_delete.html", context)
