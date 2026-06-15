# ANÁLISIS COMPLETO — MVP Fábrica de Chipá
> Análisis de solo lectura. Fecha: 2026-06-15. No se modificó ningún archivo.

---

## 1. ESTRUCTURA DEL PROYECTO

### Apps Django (INSTALLED_APPS en settings.py)
| App | Rol |
|-----|-----|
| `core` | Modelo `Sucursal`, dashboard principal |
| `materias_primas` | ABM + movimientos de materias primas |
| `productos` | ABM + egresoS de productos terminados |
| `produccion` | Órdenes de producción, recetas, lotes |
| `logistica` | Generación de ruta hacia Google Maps |
| `ia` | Predicción de demanda + endpoint STT |
| `sucursales` | Vistas y URLs para el ABM de sucursales |

> ⚠️ **BUG CRÍTICO:** `sucursales` aparece en `fabrica_chipa/urls.py` pero **NO está en INSTALLED_APPS**. No impide arrancar (no tiene modelos propios), pero es una inconsistencia que puede confundir en un `migrate` limpio.

---

### Modelos y relaciones

```
Sucursal (core)
  ├── nombre, tipo (FAB/SUC), dirección, ciudad, provincia, lat/lng, activo

MateriaPrima (materias_primas)
  └── MovimientoMateriaPrima  →  MateriaPrima, OrdenProduccion?, Usuario
        tipo: INGRESO / CONSUMO  |  cantidad: positiva (ingreso) o negativa (consumo)

Producto (productos)
  └── MovimientoProducto  →  Producto, Lote?, Usuario
        tipo: PRODUCCION / EGRESO

RecetaItem (produccion)  →  Receta  →  Producto
                         →  MateriaPrima
                            cantidad_por_unidad_producto

OrdenProduccion (produccion)  →  Producto, Usuario
Lote (produccion)             →  Producto, OrdenProduccion

DemandaHistoricaIA (ia)         →  Producto
PrediccionDemandaIA (ia)        →  Producto, Sucursal?
PrediccionDemandaDetalleIA (ia) →  PrediccionDemandaIA
```

**Stock** es un valor calculado, nunca almacenado:
- MP: `SUM(MovimientoMateriaPrima.cantidad)` por materia (positivo=ingreso, negativo=consumo)
- PT: `SUM(MovimientoProducto.cantidad)` por producto (positivo=producción, negativo=egreso)

---

### Vistas y URLs

| URL | Vista | Template |
|-----|-------|----------|
| `/` | `core.views.dashboard` | `dashboard.html` |
| `/materias-primas/` | `listar_materias_primas` | `materias_primas/listar.html` |
| `/materias-primas/ingresar/<id>/` | `ingresar_materia_prima` | `materias_primas/ingresar.html` |
| `/materias-primas/detalle/<id>/` | `detalle_materia_prima` | `materias_primas/detalle.html` |
| `/productos/` | `listar_productos` | `productos/listar.html` |
| `/produccion/` | `listar_ordenes` | `produccion/listar_op.html` |
| `/produccion/crear/` | `crear_orden_produccion` | `produccion/crear_op.html` |
| `/produccion/confirmar/<id>/` | `confirmar_orden` | `produccion/confirmar_op.html` |
| `/logistica/` | `logistica_form` | `logistica/form.html` |
| `/logistica/ruta/` | `generar_ruta` | `logistica/ruta_generada.html` |
| `/ia/` | `ia_dashboard` | `ia/dashboard.html` |
| `/ia/prediccion/<id>/` | `ver_prediccion` | `ia/ver_prediccion.html` |
| `/ia/stt/` | `transcribir_audio` | — (JSON) |
| `/sucursales/` | `listar_sucursales` | `sucursales/listar.html` |
| `/accounts/login/` | Django auth | `registration/login.html` |

---

### Plantillas HTML

- `base.html` — layout AdminLTE-style (sidebar fijo + header azul + Bootstrap 5 CDN)
- `dashboard.html` — 4 tarjetas + gráfico Chart.js + 2 tablas (TODO hardcodeado)
- `partials/voice_recorder.html` — JS que gestiona `MediaRecorder` + llamada a `/ia/stt/`
- Todas las demás siguen el patrón estándar Bootstrap 5 sin CSS adicional propio

---

### Archivos estáticos
No existe carpeta `static/` propia en el proyecto. Todo el CSS/JS viene de CDN:
- Bootstrap 5.3.2 (CSS + JS)
- Bootstrap Icons 1.11.1
- Google Fonts (Nunito)
- Chart.js (incluido inline en `dashboard.html`)

**Riesgo demo:** si no hay internet, la interfaz no se renderiza correctamente.

---

### Configuración (`settings.py`)

| Parámetro | Valor actual | Riesgo |
|-----------|-------------|--------|
| `DEBUG` | `True` | OK para demo local |
| `SECRET_KEY` | hardcodeada en código | No crítico para demo |
| `ALLOWED_HOSTS` | `[]` | OK con `runserver` |
| `DATABASE.USER` | `root` | OK para dev |
| `DATABASE.PASSWORD` | `root` | OK para dev |
| `LANGUAGE_CODE` | `en-us` | ❌ Mensajes Django en inglés |
| `TIME_ZONE` | `UTC` | ❌ Fechas en UTC, no ARG (-3h) |
| Google Credentials | `credenciales/fabrica-chipa-stt-31c285048c55.json` | Cargado en settings |

---

## 2. CÓMO SE EJECUTA

### Dependencias necesarias (requirements.txt)
```
Django==5.2.8
mysqlclient==2.2.7
djangorestframework==3.16.1
google-cloud-speech==2.34.0  ← para STT
grpcio==1.76.0               ← para google-cloud-speech
```
No hay `statsmodels`, `prophet`, `scipy` ni nada de ML real.

### Pasos para correr
```bash
# 1. Crear DB en MySQL
CREATE DATABASE fabrica_chipa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Aplicar TODAS las migraciones (incluyendo las pendientes)
python manage.py migrate

# 4. Crear superusuario
python manage.py createsuperuser

# 5. Levantar servidor
python manage.py runserver
```

### Conexión a MySQL
Hardcodeada en `settings.py`: host=localhost, user=root, password=root, db=fabrica_chipa, port=3306.
El archivo `.env` en `fabrica_chipa/.env` solo contiene una línea de bash comentada — **no se lee en ningún lado del código**. `settings.py` no usa `python-dotenv` ni `os.getenv`.

### Credenciales Google Cloud STT
La service account JSON está en `credenciales/fabrica-chipa-stt-31c285048c55.json` y se asigna vía `os.environ["GOOGLE_APPLICATION_CREDENTIALS"]` al importar `settings.py`. Este archivo está en el repositorio (¡no debería estar commiteado en un repo público!).

### Datos cargados
**No hay fixtures ni management command de seed.** Si la DB está vacía, todas las pantallas muestran estado vacío. El dashboard mostrará los valores hardcodeados en la plantilla (`|default:'14'`), pero las tablas de movimientos y predicciones mostrarán nada (el template las tiene hardcodeadas en HTML estático).

---

## 3. ESTADO DE LOS 5 FLUJOS DE LA DEMO

### Flujo A — Dashboard principal
**Estado: FUNCIONA PARCIALMENTE / RIESGOSO**

- ✅ La ruta `/` carga y no da error 500.
- ✅ El gráfico Chart.js (datos hardcodeados) se renderiza si hay internet.
- ❌ **La vista no pasa ningún contexto.** `core/views.py` línea 9: `render(request, "dashboard.html")` — sin variables. Las 4 tarjetas siempre muestran los `|default:` hardcodeados (`14`, `1`, `30 kg`, `325`), independientemente de lo que haya en la DB.
- ❌ **La tabla "Movimientos recientes" es HTML estático** con fechas "15/01", "14/01", etc. No refleja datos reales.
- ❌ **La tabla "Últimas predicciones IA" es HTML estático.** Muestra "Chipa Tradicional" y "hace 1 hora" siempre.
- ❌ El gráfico de producción también tiene datos hardcodeados ([25, 30, 28, 32, 30, 20, 15]).

### Flujo B — Gestión de inventario (ingresos de MP)
**Estado: FUNCIONA pero con falla visual importante**

- ✅ El formulario de ingreso (`/materias-primas/ingresar/<id>/`) guarda `MovimientoMateriaPrima` correctamente.
- ✅ La vista de detalle (`/materias-primas/detalle/<id>/`) calcula y muestra el stock real.
- ❌ **La lista de materias primas (`/materias-primas/`) muestra `stock_minimo` (el umbral configurado), no el stock actual** calculado desde movimientos. El badge rojo/verde compara `stock_minimo < 20`, lo cual no tiene sentido.
- ❌ El **buscador** (`?q=`) en la lista no filtra nada: la vista ignora `request.GET.get('q')`.
- ⚠️ `ingresar_materia_prima` recibe el campo `unidad` del POST pero no lo usa (lo ignora). No es un crash pero sí comportamiento inesperado.

### Flujo C — Registro por voz
**Estado: IMPLEMENTADO PERO FRÁGIL — riesgo alto en demo**

- ⚠️ **NO usa Web Speech API** (contrario a lo indicado en CLAUDE.md). Usa `MediaRecorder` + envío al backend + Google Cloud Speech-to-Text API. Esto implica:
  - Necesita **conexión a internet activa** durante la demo.
  - Necesita que la **service account JSON sea válida** y tenga el API habilitado y con cuota.
  - Latencia de round-trip al servidor (usuario habla → audio sube al servidor → Google STT → respuesta).
- ✅ Si STT funciona, el parseo en `utils/voice_parser.py` extrae cantidad, unidad y producto del texto.
- ✅ El JS en `voice_recorder.html` llena los campos del formulario con lo reconocido.
- ✅ El badge de estado (Esperando/Interpretado/Parcial/No entendido) da feedback visual.
- ❌ Si el micrófono no tiene permiso o internet falla, el botón muestra un `alert()` nativo. No es elegante en una demo.
- ⚠️ La vista `/ia/stt/` tiene `@csrf_exempt` → en producción sería una vulnerabilidad, pero para demo está bien.

### Flujo D — Orden de producción (crear → confirmar)
**Estado: LÓGICA CORRECTA pero con bug visual crítico**

**Crear orden** (`/produccion/crear/`):
- ✅ Guarda `OrdenProduccion` correctamente con producto, cantidad y fecha.
- ✅ Incluye botón de voz (usa `voice_recorder.html`).
- ✅ Validación básica: si falta campo, muestra mensaje de error y redirige.
- ⚠️ El campo `cantidad_raw.replace(",", ".")` maneja coma decimal — bien pensado.

**Confirmar orden** (`/produccion/confirmar/<id>/`):
- ❌ **BUG CRÍTICO DE TEMPLATE:** `templates/produccion/confirmar_op.html` tiene el título "Crear Orden de Producción" y un `{% for p in productos %}` pero la vista `confirmar_orden` solo pasa `{"op": op}` → el `<select>` de productos sale vacío. El template es visualmente incorrecto (parece otra pantalla de crear), aunque el POST confirma correctamente.
- ✅ La **lógica de confirmación** (`produccion/services.py:confirmar_produccion`) es correcta: obtiene receta activa, consume MP, crea lote, registra movimiento de producción. Todo en `@transaction.atomic`.
- ❌ **CRASH POTENCIAL:** `timedelta(days=producto.shelf_life_dias)` en `services.py` línea 43 falla con `TypeError` si `shelf_life_dias` es `None` (lo cual puede ocurrir si se editó el producto con ese campo vacío).
- ❌ **No hay protección contra doble confirmación.** Una misma orden puede confirmarse múltiples veces, generando lotes duplicados y consumiendo materias primas dos veces.
- ❌ Si el producto no tiene receta activa o la receta no tiene items, lanza `Exception` y se muestra un mensaje de error (esto es correcto, pero en demo se vería mal si los datos no están cargados).

### Flujo E — Dashboard de predicción (IA)
**Estado: FUNCIONA pero incompleto visualmente**

- ✅ `/ia/` lista los productos activos y permite seleccionar horizonte (7/14/30 días).
- ✅ Al hacer POST, llama a `generar_prediccion_dummy` que crea `PrediccionDemandaIA` + N `PrediccionDemandaDetalleIA` con datos sintéticos (tendencia + ruido aleatório).
- ✅ Redirige a `/ia/prediccion/<id>/` que muestra la tabla de detalle correctamente.
- ❌ **No hay gráfico Chart.js en la vista de predicción.** `ver_prediccion.html` solo muestra una tabla. El gráfico prometido en CLAUDE.md ("graficado con Chart.js") no existe en esta vista.
- ⚠️ Los campos "Desde/Hasta (histórico)" en el formulario son puramente decorativos — no se usan en el backend.
- ⚠️ El modelo usa `fuente_datos="dataset_sintetico_v1"` y `modelo="holt_winters"` en nombre pero sin lógica real. Está documentado en el template como simulación, lo cual es honesto para la tesis.

---

## 4. RIESGOS PARA LA DEMO EN VIVO

### 🔴 CRÍTICOS — pueden romper la demo

| # | Riesgo | Archivo | Impacto |
|---|--------|---------|---------|
| R1 | **Dashboard muestra datos falsos hardcodeados**. La vista no pasa contexto; los números (14 MP, 1 producto, 325 unidades) son `\|default:` fijos aunque la DB tenga datos reales. | `core/views.py:9`, `dashboard.html` | Tribunal pregunta un número y no coincide con la DB |
| R2 | **Migraciones pendientes no aplicadas** (`core:0002,0003`, `ia:0003`). Archivos presentes pero no commiteados ni aplicados a toda BD limpia. | `core/migrations/`, `ia/migrations/` | `500` al navegar si la columna `tipo` (Sucursal) o `id_sucursal` (Predicción) no existe |
| R3 | **Google Cloud STT puede fallar**: si no hay internet, si el JSON expiró, o si la API tiene cuota agotada, el botón de voz muestra un `alert("Error al transcribir: ...")` nativo. | `ia/views.py:85`, `voice_recorder.html:86-90` | El módulo de voz, punto fuerte de la tesis, falla públicamente |
| R4 | **`confirmar_op.html` muestra formulario equivocado**. Título "Crear Orden" y dropdown de productos vacío en lugar de mostrar los datos de la orden a confirmar. | `templates/produccion/confirmar_op.html` | Confunde al tribunal; parece un error grave de diseño |
| R5 | **`shelf_life_dias=None` rompe `confirmar_produccion`**. Si algún producto fue editado con ese campo en blanco, la confirmación lanza `TypeError` y aborta (aunque dentro de `@transaction.atomic` así que no corrompe datos). | `produccion/services.py:43` | Crash en el flujo principal de producción |
| R6 | **Pantallas vacías si la DB está vacía**. No hay fixtures ni seed. MP list, productos, órdenes, sucursales → todo vacío. | — | Demo imposible de hacer con datos |

### 🟡 MEDIOS — pueden generar preguntas incómodas

| # | Riesgo | Detalle |
|---|--------|---------|
| R7 | **Stock en lista de MP muestra `stock_minimo` (umbral), no el stock calculado real.** La columna "Stock" en `/materias-primas/` muestra el campo `stock_minimo` (ej: `10.00 kg`) no la suma de movimientos. | `materias_primas/listar.html:52-54` |
| R8 | **Fechas/horas en UTC** (no hora Argentina). Los timestamps de movimientos aparecen 3h antes. | `settings.py:127` |
| R9 | **Mensajes de Django en inglés** (LANGUAGE_CODE = 'en-us'). Los mensajes de error de validación del admin y de formularios aparecen en inglés. | `settings.py:123` |
| R10 | **Doble confirmación de órdenes**. Se puede confirmar la misma orden dos veces. No hay campo `estado` ni chequeo. Genera dos lotes y consume MP dos veces. | `produccion/views.py:49`, `services.py` |
| R11 | **Buscador de MP no funciona**. El formulario `?q=` existe visualmente pero la vista ignora el parámetro. | `materias_primas/views.py:14`, `listar.html:16-25` |
| R12 | **No hay gráfico Chart.js en la predicción**. La vista `/ia/prediccion/<id>/` solo tiene una tabla. El gráfico Chart.js solo existe en el dashboard (con datos hardcodeados). | `ia/ver_prediccion.html` |
| R13 | **Logística falla con `DoesNotExist`** si un ID de sucursal inválido llega al POST (ej: manipulación manual). No tiene try/except. | `logistica/views.py:48` |
| R14 | **`crear_producto` crash** si el campo `shelf_life_dias` se envía vacío: `int(request.POST.get("shelf"))` lanza `ValueError`. | `productos/views.py:24` |
| R15 | **`ingresar_materia_prima` crash** si `cantidad` no es número: `float(request.POST.get("cantidad"))` sin try/except. | `materias_primas/views.py:44` |

### 🟢 MENORES — no rompen demo pero suman ruido

| # | Riesgo | Detalle |
|---|--------|---------|
| R16 | **`sucursales` no está en INSTALLED_APPS** aunque sí en urls.py. No crasha (sin modelos propios) pero podría confundir en `./manage.py check`. | `settings.py:35-49` |
| R17 | **Service account JSON commiteada** en el repo en `credenciales/`. Riesgo de seguridad si el repo es público. | `credenciales/` |
| R18 | **El `.env` de `fabrica_chipa/.env` no se lee**. El archivo tiene una línea de bash (`export ...`), pero `settings.py` no usa `python-dotenv`. La configuración es solo de settings. | `fabrica_chipa/.env` |
| R19 | **Dependencia de CDN**: Bootstrap, Bootstrap Icons, Google Fonts y Chart.js vienen de CDN. Sin internet, la UI queda sin estilos. | `base.html:7-27` |
| R20 | **El campo `unidad` en ingreso de MP es ignorado**. El POST envía `unidad` pero `registrar_ingreso_materia_prima` no lo recibe ni lo guarda. | `materias_primas/views.py:44-53` |

---

## 5. QUICK WINS — Mejoras priorizadas (sin cambiar stack)

### Grupo A: Robustez para la demo (hacer antes de la demo)

**A1 — CRÍTICO | Crear un script de seed de datos** (30 min)
- Management command o fixture que cargue: 1 sucursal (fábrica), 3-4 materias primas con stock, 1 producto (Chipa Tradicional), 1 receta con items, 1 orden de producción ya confirmada.
- Sin datos, ningún flujo de la demo funciona.

**A2 — CRÍTICO | Arreglar el dashboard (pasar contexto real a la vista)** (20 min)
- `core/views.py`: agregar queries reales (`MateriaPrima.objects.filter(activo=True).count()`, etc.) y pasarlas como contexto.
- Reemplazar las tablas hardcodeadas de movimientos y predicciones por queries reales (últimos 5 de cada uno).

**A3 — CRÍTICO | Arreglar `confirmar_op.html`** (15 min)
- Reemplazar el template con uno que muestre los datos de la orden (`op.id_producto.nombre`, `op.cantidad_programada`, `op.fecha_produccion`) y un botón "Confirmar producción".

**A4 — CRÍTICO | Aplicar las migraciones pendientes** (5 min)
- Verificar que `python manage.py migrate` corre sin errores. Si la DB fue creada con el commit anterior, las 3 migraciones nuevas deben aplicarse.

**A5 — ALTO | Proteger `shelf_life_dias` contra None** (5 min)
- En `produccion/services.py:43`: `timedelta(days=producto.shelf_life_dias or 7)`.
- En `productos/views.py:24`: `shelf = request.POST.get("shelf") or "7"` antes del `int()`.

**A6 — ALTO | Mostrar stock real en la lista de MP** (15 min)
- En `materias_primas/views.py:listar_materias_primas`, calcular stock para cada materia y pasarlo como dict. El template lo muestra en la columna "Stock".

**A7 — MEDIO | Agregar un gráfico Chart.js en `ver_prediccion.html`** (20 min)
- Pasar los detalles como JSON al template y renderizar un line chart. Es el punto más fuerte de la demo del módulo IA.

**A8 — MEDIO | Prevenir doble confirmación** (10 min)
- Agregar campo `estado = CharField(choices=['PENDIENTE','CONFIRMADA'])` a `OrdenProduccion` y verificar en `confirmar_orden` antes de procesar.
- Alternativa más rápida: chequear `if op.cantidad_producida is not None: messages.error...; return redirect`.

**A9 — MEDIO | Agregar `sucursales` a INSTALLED_APPS** (1 min)
- Agregar `'sucursales'` al final de `INSTALLED_APPS` en `settings.py`.

### Grupo B: Pulido visual (para impresionar al tribunal)

**B1 — ALTO | Cambiar timezone y language** (2 min)
```python
LANGUAGE_CODE = 'es-ar'
TIME_ZONE = 'America/Argentina/Buenos_Aires'
USE_TZ = True
```

**B2 — MEDIO | Hacer funcionar el buscador de MP** (10 min)
- `materias_primas/views.py`: `q = request.GET.get('q', ''); materias = MateriaPrima.objects.filter(activo=True, nombre__icontains=q)`.

**B3 — MEDIO | Fallback de STT más elegante** (15 min)
- Si la API falla, mostrar un mensaje `div.alert` en el formulario en lugar de `alert()` nativo del browser.

**B4 — BAJO | Agregar estado visual a la lista de órdenes** (10 min)
- En `listar_op.html`, mostrar si la orden ya fue confirmada (badge verde "Confirmada" vs "Pendiente") basado en si `op.cantidad_producida is not None`.

**B5 — BAJO | Breadcrumbs en páginas internas** (20 min)
- Cada template tiene el bloque `{% block header %}` vacío. Agregar breadcrumbs simples mejora la navegación visible al tribunal.

**B6 — BAJO | Proteger ingresos de cantidad inválida** (5 min)
- `materias_primas/views.py:ingresar_materia_prima`: envolver `float(cantidad)` en try/except.
- `productos/views.py:egreso_producto`: ídem.

---

## PLAN DE ACCIÓN ORDENADO POR PRIORIDAD

### Antes de la demo (obligatorio)

1. `python manage.py migrate` → verificar que no hay errores
2. Crear seed/fixture con datos de ejemplo (A1)
3. Arreglar dashboard con datos reales (A2)
4. Arreglar template de confirmación de OP (A3)
5. Proteger `shelf_life_dias=None` (A5)
6. Verificar credenciales de Google STT manualmente antes de la demo

### Mejoras de alto impacto (si hay tiempo)

7. Mostrar stock real en lista de MP (A6)
8. Agregar gráfico Chart.js en vista de predicción (A7)
9. Prevenir doble confirmación (A8)
10. Timezone + language (B1)
11. Buscador de MP funcional (B2)

### Cosméticos (opcionales)

12. Sucursales en INSTALLED_APPS (A9)
13. Fallback elegante de STT (B3)
14. Estado de órdenes en lista (B4)
15. Breadcrumbs (B5)

---

## RESUMEN EJECUTIVO

El MVP tiene una arquitectura sólida y bien pensada. La separación en apps, el patrón de servicios, el manejo transaccional y el flujo de producción (BOM → consumo MP → lote → stock PT) están correctamente implementados.

**Los 3 problemas que definitivamente van a aparecer en la demo:**
1. El dashboard muestra datos falsos hardcodeados (el número que vea el tribunal no vendrá de la DB).
2. La pantalla de "Confirmar orden" tiene el template equivocado (dice "Crear Orden").
3. Si la DB está vacía, nada funciona (no hay seed).

**El riesgo técnico más alto:** el módulo de voz depende de Google Cloud STT + internet. Si alguno falla durante la demo, el módulo "estrella" no funciona. Hay que tener un plan B preparado (explicar el flujo manual como alternativa).
