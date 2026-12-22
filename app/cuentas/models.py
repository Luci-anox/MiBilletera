from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


class Cuenta(models.Model):
    TIPOS = [(t, t.capitalize()) for t in ("efectivo", "débito", "ahorro", "crédito")]
    nombre = models.CharField(max_length=50, unique=True)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    saldo_inicial = models.BigIntegerField(default=0)
    fecha_saldo_inicial = models.DateField(default=timezone.localdate)
    es_disponible = models.BooleanField(default=False)
    archivada = models.BooleanField(default=False)

    def saldo(self):
        """RN-01: siempre calculado, nunca guardado."""
        def total(qs, **f):
            return qs.filter(**f).aggregate(s=Sum("monto"))["s"] or 0
        m, e = self.movimientos, self.entradas
        return (self.saldo_inicial
                + total(m, tipo="ingreso") - total(m, tipo="gasto")
                - total(m, tipo="transferencia") + total(e, tipo="transferencia")
                + total(m, tipo="ajuste", resta=False) - total(m, tipo="ajuste", resta=True))
