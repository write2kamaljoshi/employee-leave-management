from django.urls import path

from . import views

app_name = "leaverequests"

urlpatterns = [
    path("requests/", views.request_list, name="list"),
    path("requests/new/", views.request_create, name="create"),
    path("requests/<int:pk>/cancel/", views.request_cancel, name="cancel"),
]
