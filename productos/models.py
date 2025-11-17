from django.db import models
from django.conf import settings


class Producto(models.Model):
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    unidad_medida = models.CharField(max_length=20)  # ej: unidad, kg
    shelf_life_dias = models.IntegerField(default=7)

    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultima_modificacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre


class MovimientoProducto(models.Model):
    class TipoMovimiento(models.TextChoices):
        PRODUCCION = 'PRODUCCION', 'Producción'
        EGRESO = 'EGRESO', 'Egreso'

    id_producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    id_lote = models.ForeignKey(
        'produccion.Lote',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    fecha = models.DateTimeField(auto_now_add=True)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    tipo = models.CharField(max_length=20, choices=TipoMovimiento.choices)

    observaciones = models.TextField(blank=True, null=True)
    id_usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tipo} {self.cantidad} {self.id_producto.nombre}"
