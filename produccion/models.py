from django.db import models
from django.conf import settings


class OrdenProduccion(models.Model):
    id_producto = models.ForeignKey('productos.Producto', on_delete=models.CASCADE)
    cantidad_programada = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad_producida = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    fecha_produccion = models.DateField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultima_modificacion = models.DateTimeField(auto_now=True)

    id_usuario_creador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )

    def __str__(self):
        return f"OP #{self.id} - {self.id_producto.nombre}"


class Receta(models.Model):
    id_producto = models.ForeignKey('productos.Producto', on_delete=models.CASCADE)
    nombre = models.CharField(max_length=150, blank=True, null=True)
    es_activa = models.BooleanField(default=True)

    def __str__(self):
        return f"Receta {self.id_producto.nombre}"


class RecetaItem(models.Model):
    id_receta = models.ForeignKey(Receta, on_delete=models.CASCADE)
    id_materia_prima = models.ForeignKey('materias_primas.MateriaPrima', on_delete=models.CASCADE)

    cantidad_por_unidad_producto = models.DecimalField(max_digits=10, decimal_places=2)
    unidad_medida = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        return f"{self.id_materia_prima.nombre} para {self.id_receta.id_producto.nombre}"


class Lote(models.Model):
    codigo_lote = models.CharField(max_length=100, unique=True)
    id_producto = models.ForeignKey('productos.Producto', on_delete=models.CASCADE)
    id_orden_produccion = models.ForeignKey(OrdenProduccion, on_delete=models.CASCADE)

    fecha_produccion = models.DateField()
    fecha_vencimiento = models.DateField()

    cantidad_inicial = models.DecimalField(max_digits=10, decimal_places=2)

    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Lote {self.codigo_lote} - {self.id_producto.nombre}"

