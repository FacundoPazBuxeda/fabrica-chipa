from django.db import models
from django.conf import settings


class MateriaPrima(models.Model):
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    unidad_medida = models.CharField(max_length=20)  # ej: kg, g, litros
    stock_minimo = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)

    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultima_modificacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre


class MovimientoMateriaPrima(models.Model):
    class TipoMovimiento(models.TextChoices):
        INGRESO = 'INGRESO', 'Ingreso'
        CONSUMO = 'CONSUMO', 'Consumo'

    id_materia_prima = models.ForeignKey(MateriaPrima, on_delete=models.CASCADE)
    fecha = models.DateTimeField(auto_now_add=True)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    tipo = models.CharField(max_length=20, choices=TipoMovimiento.choices)

    # producción opcional (consumo)
    id_orden_produccion = models.ForeignKey(
        'produccion.OrdenProduccion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    observaciones = models.TextField(blank=True, null=True)
    id_usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tipo} {self.cantidad} {self.id_materia_prima.nombre}"

