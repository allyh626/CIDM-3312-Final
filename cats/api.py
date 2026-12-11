"""The JSON API under /api/. Views stay thin: they call the same functions as the pages."""

import logging

from rest_framework import exceptions, mixins, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .feed import FeedError, get_cats
from .pagination import CatSearchPagination
from .search import find_cat, parse_query, search_cats
from .serializers import ListedCatSerializer

# The same words the cat detail page shows for a cat that has left the shelter.
NOT_LISTED = "This cat is no longer listed at the shelter. It may have been adopted."


logger = logging.getLogger(__name__)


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
