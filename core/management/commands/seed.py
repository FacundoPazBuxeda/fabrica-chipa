"""
python manage.py seed [--reset]

Loads synthetic demo data (branches, raw materials, a product with its recipe,
production orders and demand forecasts). Idempotent: existing rows are reused.
--reset deletes the demo data first.

The demo user is read from DEMO_ADMIN_USERNAME / DEMO_ADMIN_PASSWORD.
If no password is configured, a random one is generated and printed once.
"""

import secrets

import environ
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from datetime import date, timedelta
import random


class Command(BaseCommand):
    help = "Carga datos de demo para el MVP Fábrica de Chipá"

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra los datos existentes antes de cargar los de demo",
        )

    def handle(self, *args, **options):
        if options["reset"]:
            self._reset()

        with transaction.atomic():
            usuario = self._crear_usuario()
            sucursales = self._crear_sucursales()
            materias = self._crear_materias_primas(usuario)
            producto = self._crear_producto()
            self._crear_receta(producto, materias)
            self._crear_orden_produccion(producto, usuario)
            self._crear_predicciones(producto)

        self.stdout.write(self.style.SUCCESS("\n[OK] Demo data loaded."))
        self.stdout.write(f"   User: {usuario.username}")

    # ------------------------------------------------------------------ #

    def _reset(self):
        from materias_primas.models import MovimientoMateriaPrima, MateriaPrima
        from productos.models import MovimientoProducto, Producto
        from produccion.models import Lote, OrdenProduccion, Receta, RecetaItem
        from ia.models import PrediccionDemandaDetalleIA, PrediccionDemandaIA, DemandaHistoricaIA
        from core.models import Sucursal

        self.stdout.write("  Borrando datos existentes...")
        PrediccionDemandaDetalleIA.objects.all().delete()
        PrediccionDemandaIA.objects.all().delete()
        DemandaHistoricaIA.objects.all().delete()
        MovimientoProducto.objects.all().delete()
        Lote.objects.all().delete()
        OrdenProduccion.objects.all().delete()
        RecetaItem.objects.all().delete()
        Receta.objects.all().delete()
        MovimientoMateriaPrima.objects.all().delete()
        MateriaPrima.objects.all().delete()
        Producto.objects.all().delete()
        Sucursal.objects.all().delete()

    def _crear_usuario(self):
        env = environ.Env()
        username = env("DEMO_ADMIN_USERNAME", default="admin")
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"is_staff": True, "is_superuser": True, "email": "admin@example.com"},
        )
        if created:
            password = env("DEMO_ADMIN_PASSWORD", default="")
            if not password:
                password = secrets.token_urlsafe(12)
                self.stdout.write(
                    self.style.WARNING(f"  [!] DEMO_ADMIN_PASSWORD not set. Generated password: {password}")
                )
            user.set_password(password)
            user.save()
            self.stdout.write(f"  [+] User '{username}' created")
        else:
            self.stdout.write(f"  [=] User '{username}' already exists")
        return user

    def _crear_sucursales(self):
        from core.models import Sucursal

        datos = [
            {
                "nombre": "Fábrica Central",
                "tipo": Sucursal.Tipo.FABRICA,
                "direccion": "Av. Belgrano (Sur) 1240",
                "ciudad": "Santiago del Estero",
                "provincia": "Santiago del Estero",
                "codigo_postal": "4200",
                "latitud": -27.7920,
                "longitud": -64.2580,
            },
            {
                "nombre": "Sucursal Centro",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "Independencia 350",
                "ciudad": "Santiago del Estero",
                "provincia": "Santiago del Estero",
                "codigo_postal": "4200",
                "latitud": -27.7955,
                "longitud": -64.2620,
            },
            {
                "nombre": "Sucursal Norte",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "Av. Roca (Norte) 720",
                "ciudad": "Santiago del Estero",
                "provincia": "Santiago del Estero",
                "codigo_postal": "4200",
                "latitud": -27.7820,
                "longitud": -64.2595,
            },
            {
                "nombre": "Sucursal Parque Aguirre",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "Av. Costanera 1500",
                "ciudad": "Santiago del Estero",
                "provincia": "Santiago del Estero",
                "codigo_postal": "4200",
                "latitud": -27.7880,
                "longitud": -64.2520,
            },
            {
                "nombre": "Sucursal La Banda",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "Av. Besares 450",
                "ciudad": "La Banda",
                "provincia": "Santiago del Estero",
                "codigo_postal": "4300",
                "latitud": -27.7345,
                "longitud": -64.2430,
            },
            {
                "nombre": "Sucursal Tucumán Centro",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "San Martín 650",
                "ciudad": "San Miguel de Tucumán",
                "provincia": "Tucumán",
                "codigo_postal": "4000",
                "latitud": -26.8245,
                "longitud": -65.2030,
            },
            {
                "nombre": "Sucursal Tucumán Norte",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "Av. Mate de Luna 1820",
                "ciudad": "San Miguel de Tucumán",
                "provincia": "Tucumán",
                "codigo_postal": "4000",
                "latitud": -26.8150,
                "longitud": -65.2280,
            },
            {
                "nombre": "Sucursal Salta",
                "tipo": Sucursal.Tipo.SUCURSAL,
                "direccion": "España 480",
                "ciudad": "Salta",
                "provincia": "Salta",
                "codigo_postal": "4400",
                "latitud": -24.7880,
                "longitud": -65.4120,
            },
        ]

        sucursales = []
        for d in datos:
            obj, created = Sucursal.objects.get_or_create(nombre=d["nombre"], defaults=d)
            sucursales.append(obj)
            estado = "creada" if created else "ya existe"
            self.stdout.write(f"  [S] Sucursal '{obj.nombre}' {estado}")
        return sucursales

    def _crear_materias_primas(self, usuario):
        from materias_primas.models import MateriaPrima
        from materias_primas.services import registrar_ingreso_materia_prima

        datos = [
            {"nombre": "Harina de Mandioca", "unidad_medida": "kg", "stock_minimo": 20, "stock_inicial": 150},
            {"nombre": "Queso Paraguay",      "unidad_medida": "kg", "stock_minimo": 10, "stock_inicial": 60},
            {"nombre": "Huevos",              "unidad_medida": "unidad", "stock_minimo": 24, "stock_inicial": 120},
            {"nombre": "Leche",               "unidad_medida": "litro", "stock_minimo": 5, "stock_inicial": 30},
            {"nombre": "Sal",                 "unidad_medida": "kg", "stock_minimo": 2, "stock_inicial": 15},
            {"nombre": "Manteca",             "unidad_medida": "kg", "stock_minimo": 5, "stock_inicial": 25},
        ]

        materias = {}
        for d in datos:
            stock_inicial = d.pop("stock_inicial")
            obj, created = MateriaPrima.objects.get_or_create(nombre=d["nombre"], defaults=d)
            materias[obj.nombre] = obj

            if created:
                registrar_ingreso_materia_prima(
                    materia_id=obj.id,
                    cantidad=stock_inicial,
                    usuario=usuario,
                    observaciones="Stock inicial — cargado por seed",
                )
                self.stdout.write(f"  [MP] MP '{obj.nombre}' creada (stock: {stock_inicial} {obj.unidad_medida})")
            else:
                self.stdout.write(f"  [MP] MP '{obj.nombre}' ya existe")
        return materias

    def _crear_producto(self):
        from productos.models import Producto

        producto, created = Producto.objects.get_or_create(
            nombre="Chipa Tradicional",
            defaults={
                "descripcion": "Chipa de almidón de mandioca con queso Paraguay",
                "unidad_medida": "kg",
                "shelf_life_dias": 3,
                "activo": True,
            },
        )
        estado = "creado" if created else "ya existe"
        self.stdout.write(f"  [PT] Producto 'Chipa Tradicional' {estado}")
        return producto

    def _crear_receta(self, producto, materias):
        from produccion.models import Receta, RecetaItem

        receta, created = Receta.objects.get_or_create(
            id_producto=producto,
            defaults={"nombre": "Receta Chipa Tradicional", "es_activa": True},
        )
        if not created:
            self.stdout.write("  [REC] Receta ya existe")
            return receta

        # BOM: cantidades por kg de producto terminado
        items = [
            ("Harina de Mandioca", 0.55, "kg"),
            ("Queso Paraguay",     0.20, "kg"),
            ("Huevos",             0.10, "unidad"),
            ("Leche",              0.08, "litro"),
            ("Sal",                0.02, "kg"),
            ("Manteca",            0.05, "kg"),
        ]

        for nombre_mp, cantidad, unidad in items:
            mp = materias.get(nombre_mp)
            if mp:
                RecetaItem.objects.get_or_create(
                    id_receta=receta,
                    id_materia_prima=mp,
                    defaults={
                        "cantidad_por_unidad_producto": cantidad,
                        "unidad_medida": unidad,
                    },
                )

        self.stdout.write("  [REC] Receta Chipa Tradicional creada con 6 ingredientes")
        return receta

    def _crear_orden_produccion(self, producto, usuario):
        from produccion.models import OrdenProduccion
        from produccion.services import confirmar_produccion

        # Creamos 3 órdenes históricas (ya confirmadas) y 1 pendiente
        ordenes_hist = [
            {"cantidad": 30, "dias_atras": 7},
            {"cantidad": 25, "dias_atras": 4},
            {"cantidad": 35, "dias_atras": 1},
        ]

        for h in ordenes_hist:
            fecha = date.today() - timedelta(days=h["dias_atras"])
            op, created = OrdenProduccion.objects.get_or_create(
                id_producto=producto,
                fecha_produccion=fecha,
                cantidad_programada=h["cantidad"],
                defaults={"id_usuario_creador": usuario},
            )
            if created and op.cantidad_producida is None:
                try:
                    lote = confirmar_produccion(op.id, usuario)
                    self.stdout.write(
                        f"  [OP]  OP #{op.id} ({h['cantidad']} kg, hace {h['dias_atras']} dias) -> {lote.codigo_lote}"
                    )
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"  [!]  No se pudo confirmar OP: {e}"))

        # Una orden pendiente para demostrar el flujo en vivo
        op_pendiente, created = OrdenProduccion.objects.get_or_create(
            id_producto=producto,
            fecha_produccion=date.today(),
            cantidad_programada=20,
            defaults={"id_usuario_creador": usuario, "cantidad_producida": None},
        )
        if created:
            self.stdout.write("  [PEND] Orden pendiente de hoy creada (lista para confirmar en la demo)")
        else:
            self.stdout.write("  [PEND] Orden pendiente ya existe")

    def _crear_predicciones(self, producto):
        from ia.services import generar_prediccion

        # Solo crear si no hay predicciones
        from ia.models import PrediccionDemandaIA
        if PrediccionDemandaIA.objects.filter(id_producto=producto).exists():
            self.stdout.write("  [IA] Predicciones ya existen")
            return

        for horizonte in [7, 14]:
            pred = generar_prediccion(producto=producto, horizonte_dias=horizonte)
            self.stdout.write(f"  [IA] Predicción de {horizonte} días generada (id={pred.id})")
