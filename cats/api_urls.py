from rest_framework import permissions, routers

from . import api

app_name = "api"


class PublicRootView(routers.APIRootView):
    """The browsable API's front page. Public, like the cat search it links to."""

    permission_classes = [permissions.AllowAny]


class Router(routers.DefaultRouter):
    APIRootView = PublicRootView


router = Router()
router.register("cats", api.CatViewSet, basename="cat")
router.register("saved-cats", api.SavedCatViewSet, basename="saved-cat")
router.register("collections", api.CollectionViewSet, basename="collection")

urlpatterns = router.urls
