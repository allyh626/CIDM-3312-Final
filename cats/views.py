from django.shortcuts import render

from .feed import FeedError, get_cats


def search(request):
    """Every adoptable cat at the shelter, as photo cards. Public."""
    try:
        cats = get_cats()
        error = None
    except FeedError as exc:
        cats = []
        error = str(exc)
    return render(request, "cats/search.html", {"cats": cats, "feed_error": error})
