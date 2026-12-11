from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from .feed import FeedError, get_cats
from .search import (
    AGE_CHOICES,
    COAT_CHOICES,
    COLOR_CHOICES,
    DEFAULT_SORT,
    SEX_CHOICES,
    SORT_CHOICES,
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


def find_cat(cats, animal_id):
    """The listed cat with this animal ID, ignoring case, or None."""
    wanted = animal_id.casefold()
    return next((cat for cat in cats if cat.animal_id.casefold() == wanted), None)


def cat_detail(request, animal_id):
    """One cat's page, read from the cached list. Public."""
    try:
        cat = find_cat(get_cats(), animal_id)
    except FeedError as exc:
        return render(request, "cats/detail.html", {"feed_error": str(exc)})
    if cat is None:
        # A friendly page with an honest status: the cat may have been adopted.
        return render(request, "cats/detail.html", {"gone": True}, status=404)
    if cat.animal_id != animal_id:
        # A hand-typed link like /cats/a542376/: send it to the cat's real address.
        return redirect("cats:detail", cat.animal_id, permanent=True)
    return render(request, "cats/detail.html", {"cat": cat, "shelter": SHELTER})
