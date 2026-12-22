from django.urls import path
from django.views.generic import RedirectView
from movimientos import views
urlpatterns = [
    path("", RedirectView.as_view(url="/registro/")),
    path("registro/", views.registro),
]
