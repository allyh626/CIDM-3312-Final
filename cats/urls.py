from django.urls import path

from . import views

app_name = "cats"

urlpatterns = [
    path("", views.search, name="search"),
    path("cats/<str:animal_id>/", views.cat_detail, name="detail"),
]
