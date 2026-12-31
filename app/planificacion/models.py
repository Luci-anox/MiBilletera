import calendar
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Recurrente(models.Model):
    TIPOS = [("ingreso", "Ingreso"), ("gasto", "Gasto")]
    FRECUENCIAS = [
        ("semanal", "Semanal"),
        ("quincenal", "Quincenal"),
        ("mensual", "Mensual"),
        ("anual", "Anual"),
    ]
    NATURALEZAS = [("fijo", "Fijo"), ("variable", "Variable")]

    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    monto = models.BigIntegerField(validators=[MinValueValidator(1)])
    cuenta = models.ForeignKey("cuentas.Cuenta", models.PROTECT, related_name="recurrentes")
    categoria = models.ForeignKey("movimientos.Categoria", models.PROTECT, related_name="recurrentes")
    frecuencia = models.CharField(max_length=12, choices=FRECUENCIAS)
    proximo_vencimiento = models.DateField()
    dia_base = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        null=True, blank=True,
    )
    naturaleza = models.CharField(max_length=10, default="fijo", choices=NATURALEZAS)
    es_suscripcion = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["proximo_vencimiento", "nombre", "id"]

    def save(self, *args, **kwargs):
        if self.dia_base is None and self.proximo_vencimiento:
            self.dia_base = self.proximo_vencimiento.day
        super().save(*args, **kwargs)

    def clean(self):
        if self.tipo not in ("ingreso", "gasto"):
            raise ValidationError("El tipo debe ser ingreso o gasto.")
        if self.categoria_id and self.categoria.tipo != self.tipo:
            raise ValidationError("La categoría no coincide con el tipo del recurrente.")
        if self._state.adding and self.cuenta_id and self.cuenta.archivada:
            raise ValidationError("La cuenta debe estar activa.")
        if self._state.adding and self.categoria_id and self.categoria.archivada:
            raise ValidationError("La categoría debe estar activa.")

    def calcular_siguiente_fecha(self, desde=None):
        """Avanza proximo_vencimiento según frecuencia (quincenal = +15 días)."""
        base = desde or self.proximo_vencimiento
        if self.frecuencia == "semanal":
            return base + timedelta(days=7)
        if self.frecuencia == "quincenal":
            return base + timedelta(days=15)
        meses = 12 if self.frecuencia == "anual" else 1
        total_meses = (base.year * 12 + (base.month - 1)) + meses
        anio = total_meses // 12
        mes = total_meses % 12 + 1
        ultimo = calendar.monthrange(anio, mes)[1]
        dia_objetivo = self.dia_base or base.day
        return date(anio, mes, min(dia_objetivo, ultimo))

    def avanzar(self):
        self.proximo_vencimiento = self.calcular_siguiente_fecha()
        self.save(update_fields=["proximo_vencimiento"])


class Meta(models.Model):
    nombre = models.CharField(max_length=80)
    monto_objetivo = models.BigIntegerField(validators=[MinValueValidator(1)])
    fecha_objetivo = models.DateField(null=True, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["-activa", "fecha_objetivo", "nombre", "id"]

    def avance(self):
        """RN-14: suma de aportes hacia ahorro menos retiros desde ahorro."""
        aportes = 0
        for m in self.aportes.select_related("cuenta", "cuenta_destino").filter(tipo="transferencia"):
            dest_es_ahorro = bool(m.cuenta_destino_id and m.cuenta_destino.tipo == "ahorro")
            orig_es_ahorro = m.cuenta.tipo == "ahorro"
            if dest_es_ahorro and not orig_es_ahorro:
                aportes += m.monto
            elif orig_es_ahorro and not dest_es_ahorro:
                aportes -= m.monto
        return aportes
