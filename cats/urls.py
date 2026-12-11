from django.urls import path

from . import views

app_name = "cats"

urlpatterns = [
    path("", views.search, name="search"),
    path("cats/<str:animal_id>/", views.cat_detail, name="detail"),
    path("cats/<str:animal_id>/save/", views.save, name="save"),
    path("my-collections/", views.my_collections, name="my-collections"),
    path("saved-cats/<int:pk>/", views.saved_cat_detail, name="saved-cat"),
    path("saved-cats/<int:pk>/delete/", views.saved_cat_delete, name="saved-cat-delete"),
]
