"""The JSON API under /api/. Views stay thin: they call the same functions as the pages."""

import logging

from rest_framework import exceptions, mixins, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .browsing import filter_saved_cats, parse_saved_query
from .checking import check_saved_cats
from .feed import FeedError, get_cats
from .models import Collection, SavedCat
from .pagination import CatSearchPagination, ForgivingPageNumberPagination
from .search import find_cat, parse_query, search_cats
from .serializers import CollectionSerializer, ListedCatSerializer, SavedCatSerializer

# The same words the cat detail page shows for a cat that has left the shelter.
NOT_LISTED = "This cat is no longer listed at the shelter. It may have been adopted."


logger = logging.getLogger(__name__)


def my_collection_from(user, value):
    """The user's own collection with this ID, or None when value isn't one."""
    try:
        pk = int(value)
    except TypeError, ValueError:
        return None
    return Collection.objects.filter(user=user, pk=pk).first()


def exception_handler(exc, context):
    """DRF's handler, plus: a feed failure is a 503 whose `detail` is the same plain-language
    message the pages show."""
    if isinstance(exc, FeedError):
        logger.warning("County feed failure in the API: %s", exc)
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return drf_exception_handler(exc, context)


class CatViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """The shelter's adoptable cats. Public and read-only."""

    serializer_class = ListedCatSerializer
    pagination_class = CatSearchPagination
    permission_classes = [permissions.AllowAny]
    lookup_field = "animal_id"
    lookup_value_regex = "[^/]+"

    def get_queryset(self):
        # The same filters and sort as the Search page, from the same address parameters.
        # Kept for the request: the browsable API calls this again while drawing the page,
        # outside the view's error handling, so a second feed fetch there could be a raw 500.
        if not hasattr(self, "_results"):
            self._results = search_cats(get_cats(), parse_query(self.request.query_params))
        return self._results

    def get_object(self):
        """The listed cat with the address's animal ID (ignoring case), from the cached list."""
        cat = find_cat(get_cats(), self.kwargs[self.lookup_field])
        if cat is None:
            raise exceptions.NotFound(NOT_LISTED)
        return cat


class SavedCatViewSet(viewsets.ModelViewSet):
    """The signed-in user's saved cats. Anyone else's return 404."""

    serializer_class = SavedCatSerializer
    pagination_class = ForgivingPageNumberPagination
    # Updates are partial (PATCH): only the note and collections can change.
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        saved_cats = SavedCat.objects.filter(user=self.request.user).prefetch_related("collections")
        if self.action != "list":
            return saved_cats.select_related("cat")
        # The same status filter and sorts as the My collections pages, plus ?collection=<id>
        # for one of the user's collections. Values that aren't valid are ignored.
        params = self.request.query_params
        collection = my_collection_from(self.request.user, params.get("collection"))
        if collection is not None:
            saved_cats = saved_cats.filter(collections=collection)
        return filter_saved_cats(saved_cats, parse_saved_query(params))

    def list(self, request, *args, **kwargs):
        """The user's saved cats, checked against the shelter's list first, as on the pages.

        If the feed is down, the stored details are still listed, with check_failed true,
        so saved cats keep working during an outage.
        """
        try:
            check_saved_cats(request.user)
            failed = False
        except FeedError as exc:
            logger.warning("Couldn't check saved cats in the API: %s", exc)
            failed = True
        response = super().list(request, *args, **kwargs)
        response.data["check_failed"] = failed
        return response

    def retrieve(self, request, *args, **kwargs):
        """One saved cat, checked against the shelter's list first, as on its page.

        Another user's saved cat is a 404 before the feed is read. A feed failure is a 503.
        """
        saved = self.get_object()
        check_saved_cats(request.user)
        saved.cat.refresh_from_db()
        return Response(self.get_serializer(saved).data)


class CollectionViewSet(viewsets.ModelViewSet):
    """The signed-in user's collections. Anyone else's return 404."""

    serializer_class = CollectionSerializer
    pagination_class = ForgivingPageNumberPagination

    def get_queryset(self):
        return Collection.objects.filter(user=self.request.user).prefetch_related("saved_cats")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
