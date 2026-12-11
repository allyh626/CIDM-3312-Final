from django.urls import path

from . import views

app_name = "cats"

urlpatterns = [
    path("", views.search, name="search"),
    path("cats/<str:animal_id>/", views.cat_detail, name="detail"),
    path("cats/<str:animal_id>/save/", views.save, name="save"),
    path("my-collections/", views.my_collections, name="my-collections"),
    path("my-collections/new/", views.collection_new, name="collection-new"),
    path("my-collections/<int:pk>/", views.my_collections, name="collection"),
    path("my-collections/<int:pk>/edit/", views.collection_edit, name="collection-edit"),
    path("my-collections/<int:pk>/delete/", views.collection_delete, name="collection-delete"),
    path("saved-cats/<int:pk>/", views.saved_cat_detail, name="saved-cat"),
    path("saved-cats/<int:pk>/delete/", views.saved_cat_delete, name="saved-cat-delete"),
]
