from django.core.paginator import Paginator
from django.shortcuts import render

from .feed import FeedError, get_cats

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
    """Every adoptable cat at the shelter, as photo cards, 24 per page. Public."""
    try:
        cats = get_cats()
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
            "page": page,
            "page_links": page_links,
            "previous_url": page_url(request, page.number - 1) if page.has_previous() else None,
            "next_url": page_url(request, page.number + 1) if page.has_next() else None,
        },
    )
