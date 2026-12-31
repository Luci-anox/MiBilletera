from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Categoria(models.Model):
    TIPOS = [("ingreso", "Ingreso"), ("gasto", "Gasto")]
    nombre = models.CharField(max_length=60)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    color = models.CharField(max_length=7)
    orden = models.PositiveIntegerField(default=0)
    clasificacion = models.CharField(max_length=10, blank=True, choices=[
        ("necesidad", "Necesidad"), ("gusto", "Gusto"), ("ahorro", "Ahorro")])
    archivada = models.BooleanField(default=False)

    class Meta:
        ordering = ["orden", "nombre"]
        unique_together = [("nombre", "tipo")]


class Etiqueta(models.Model):
    nombre = models.CharField(max_length=40, unique=True)
    archivada = models.BooleanField(default=False)

    class Meta:
        ordering = ["archivada", "nombre"]


class DiaSinGastos(models.Model):
    fecha = models.DateField(unique=True)

    class Meta:
        ordering = ["-fecha"]


class Movimiento(models.Model):
    TIPOS = [(t, t.capitalize()) for t in ("ingreso", "gasto", "transferencia", "ajuste")]
    fecha = models.DateField()
    monto = models.BigIntegerField(validators=[MinValueValidator(1)])
    tipo = models.CharField(max_length=15, choices=TIPOS)
    cuenta = models.ForeignKey("cuentas.Cuenta", models.PROTECT, related_name="movimientos")
    cuenta_destino = models.ForeignKey("cuentas.Cuenta", models.PROTECT, null=True, blank=True, related_name="entradas")
    categoria = models.ForeignKey(Categoria, models.PROTECT, null=True, blank=True)
    nota = models.TextField(blank=True)
    naturaleza = models.CharField(max_length=10, default="variable", choices=[("fijo", "Fijo"), ("variable", "Variable")])
    resta = models.BooleanField(default=False)  # solo ajustes negativos
    etiquetas = models.ManyToManyField(Etiqueta, blank=True, related_name="movimientos")
    recurrente = models.ForeignKey("planificacion.Recurrente", models.SET_NULL, null=True, blank=True, related_name="movimientos")
    meta = models.ForeignKey("planificacion.Meta", models.SET_NULL, null=True, blank=True, related_name="aportes")

    class Meta:
        ordering = ["-fecha", "-id"]

    def clean(self):
        if self.fecha and self.fecha > timezone.localdate():
            raise ValidationError("La fecha no puede ser futura.")
        if self.fecha and self.cuenta_id and self.fecha < self.cuenta.fecha_saldo_inicial:
            raise ValidationError(
                f"La fecha no puede ser anterior al saldo inicial de {self.cuenta.nombre} ({self.cuenta.fecha_saldo_inicial:%d/%m/%Y})."
            )
        if self.tipo in ("ingreso", "gasto"):
            if not self.categoria or self.categoria.tipo != self.tipo:
                raise ValidationError("Falta una categoría del tipo correcto.")
        if self.tipo == "transferencia":
            if not self.cuenta_destino_id or self.cuenta_destino_id == self.cuenta_id:
                raise ValidationError("Origen y destino deben ser distintos.")
            if self.fecha and self.fecha < self.cuenta_destino.fecha_saldo_inicial:
                raise ValidationError(
                    f"La fecha no puede ser anterior al saldo inicial de {self.cuenta_destino.nombre} ({self.cuenta_destino.fecha_saldo_inicial:%d/%m/%Y})."
                )
            if self._state.adding and self.cuenta_id and (self.cuenta.archivada or self.cuenta_destino.archivada):
                raise ValidationError("Origen y destino deben ser cuentas activas.")
