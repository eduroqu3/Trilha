from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("", views.landing_page, name="home"),
    path("conta/", include("accounts.urls")),
    path("admin/", admin.site.urls),
]
