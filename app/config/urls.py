from django.urls import path
from cuentas import views as cuentas_views
from movimientos import views
from planificacion import views as plan_views
from reportes import views as reportes_views
from respaldos import views as respaldos_views
urlpatterns = [
    path("", reportes_views.inicio),
    path("inicio/", reportes_views.inicio),
    path("anual/", reportes_views.anual),
    path("anual/evolucion-diaria/", reportes_views.evolucion_diaria),
    path("calendario/", reportes_views.calendario),
    path("reparto/", reportes_views.reparto),
    path("registro/", views.registro),
    path("registro/sin-gastos/", views.dia_sin_gastos),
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
    path("etiquetas/crear/", views.etiqueta_crear),
    path("etiquetas/<int:pk>/archivar/", views.etiqueta_archivar),
    path("movimientos/", views.movimientos),
    path("movimientos/<int:pk>/editar/", views.movimiento_editar),
    path("movimientos/<int:pk>/borrar/", views.movimiento_borrar),
    path("planificado/", plan_views.planificado),
    path("planificado/crear/", plan_views.recurrente_crear),
    path("planificado/<int:pk>/editar/", plan_views.recurrente_editar),
    path("planificado/<int:pk>/toggle/", plan_views.recurrente_toggle),
    path("planificado/<int:pk>/confirmar/", plan_views.recurrente_confirmar),
    path("planificado/<int:pk>/omitir/", plan_views.recurrente_omitir),
    path("metas/", plan_views.metas),
    path("metas/crear/", plan_views.meta_crear),
    path("metas/<int:pk>/editar/", plan_views.meta_editar),
    path("metas/<int:pk>/toggle/", plan_views.meta_toggle),
    path("respaldos/", respaldos_views.respaldos),
    path("respaldos/crear/", respaldos_views.crear),
]
