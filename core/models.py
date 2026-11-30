from django.db import models


class Sucursal(models.Model):

    class Tipo(models.TextChoices):
        FABRICA = "FAB", "Fábrica"
        SUCURSAL = "SUC", "Sucursal"

    nombre = models.CharField(max_length=150)
    tipo = models.CharField(
        max_length=38,
        choices=Tipo.choices,
        default=Tipo.SUCURSAL
    )

    direccion = models.CharField(max_length=200, blank=True, null=True)
    ciudad = models.CharField(max_length=100, blank=True, null=True)
    provincia = models.CharField(max_length=100, blank=True, null=True)
    codigo_postal = models.CharField(max_length=20, blank=True, null=True)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)

    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultima_modificacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre
