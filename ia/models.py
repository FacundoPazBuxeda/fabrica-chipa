from django.db import models


class DemandaHistoricaIA(models.Model):
    id_producto = models.ForeignKey('productos.Producto', on_delete=models.CASCADE, null=True, blank=True)
    
    fecha = models.DateField()
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.fecha} - {self.cantidad}"


class PrediccionDemandaIA(models.Model):
    id_producto = models.ForeignKey('productos.Producto', on_delete=models.CASCADE)

    # NUEVO: sucursal opcional (para poder filtrar por fábrica/sucursal en el futuro)
    id_sucursal = models.ForeignKey(
        'core.Sucursal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='predicciones_ia'
    )
    
    modelo = models.CharField(max_length=100)
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    horizonte_dias = models.IntegerField(default=7)
    fuente_datos = models.CharField(max_length=100)

    # Backtesting metrics (rolling origin, same horizon as the forecast).
    mape_modelo = models.FloatField(null=True, blank=True)
    mape_baseline = models.FloatField(null=True, blank=True)
    backtest_folds = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self):
        return f"Predicción {self.modelo} - {self.id_producto.nombre}"


class PrediccionDemandaDetalleIA(models.Model):
    id_prediccion = models.ForeignKey(PrediccionDemandaIA, on_delete=models.CASCADE)
    
    fecha = models.DateField()
    cantidad_predicha = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.fecha}: {self.cantidad_predicha}"
