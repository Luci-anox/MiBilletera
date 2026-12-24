from django.db import models

class Respaldo(models.Model):
    fecha = models.DateTimeField(auto_now_add=True)
    archivo = models.CharField(max_length=500)


class Configuracion(models.Model):
    ruta_respaldos = models.CharField(max_length=500)
    fecha_inicio_uso = models.DateField(null=True, blank=True)