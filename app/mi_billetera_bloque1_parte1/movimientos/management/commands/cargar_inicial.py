from django.core.management.base import BaseCommand
from cuentas.models import Cuenta
from movimientos.models import Categoria

CATEGORIAS = [('gasto', 'Almuerzo', '#e07a5f', 'necesidad'), ('gasto', 'Mercadería', '#81b29a', 'necesidad'), ('gasto', 'Transporte', '#3d5a80', 'necesidad'), ('gasto', 'Aseo del hogar', '#98c1d9', 'necesidad'), ('gasto', 'Aseo personal', '#b5a3d6', 'necesidad'), ('gasto', 'Arriendo', '#5c677d', 'necesidad'), ('gasto', 'Trabajo', '#8d99ae', 'necesidad'), ('gasto', 'Mensualidades y suscripciones', '#f2cc8f', 'gusto'), ('gasto', 'Antojos y snacks', '#ee9b00', 'gusto'), ('gasto', 'Salidas', '#ca6702', 'gusto'), ('gasto', 'Ropa', '#9b2226', 'gusto'), ('gasto', 'Viajes', '#0a9396', 'gusto'), ('gasto', 'Varios', '#adb5bd', 'gusto'), ('ingreso', 'Junaeb', '#2e8b57', ''), ('ingreso', 'Beca arriendo', '#52b788', ''), ('ingreso', 'Trabajo', '#74c69d', ''), ('ingreso', 'Familia y regalos', '#95d5b2', ''), ('ingreso', 'Otros ingresos', '#b7e4c7', '')]


class Command(BaseCommand):
    def handle(self, *args, **options):
        if not Cuenta.objects.exists():
            for n, t, d in [("Efectivo", "efectivo", True), ("Débito", "débito", True), ("Ahorro", "ahorro", False)]:
                Cuenta.objects.create(nombre=n, tipo=t, es_disponible=d)
        if not Categoria.objects.exists():
            for i, (t, n, c, k) in enumerate(CATEGORIAS):
                Categoria.objects.create(tipo=t, nombre=n, color=c, clasificacion=k, orden=i)
