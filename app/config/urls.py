from django.urls import path
from cuentas import views as cuentas_views
from movimientos import views
from reportes import views as reportes_views
from respaldos import views as respaldos_views
urlpatterns = [
    path("", reportes_views.inicio),
    path("inicio/", reportes_views.inicio),
    path("anual/", reportes_views.anual),
    path("registro/", views.registro),
    path("cuentas/", cuentas_views.cuentas),
    path("cuentas/crear/", cuentas_views.crear),
    path("cuentas/<int:pk>/editar/", cuentas_views.editar),
    path("cuentas/<int:pk>/archivar/", cuentas_views.archivar),
    path("cuentas/transferir/", cuentas_views.transferir),
    path("cuentas/ajustar/", cuentas_views.ajustar),
    path("categorias/", views.categorias),
    path("categorias/crear/", views.categoria_crear),
    path("categorias/<int:pk>/editar/", views.categoria_editar),
    path("categorias/<int:pk>/mover/", views.categoria_mover),
    path("categorias/<int:pk>/archivar/", views.categoria_archivar),
    path("movimientos/", views.movimientos),
    path("movimientos/<int:pk>/editar/", views.movimiento_editar),
    path("movimientos/<int:pk>/borrar/", views.movimiento_borrar),
    path("respaldos/", respaldos_views.respaldos),
    path("respaldos/crear/", respaldos_views.crear),
]
