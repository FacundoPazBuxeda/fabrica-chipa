# CLAUDE.md — Prototipo "Sistema Inteligente de Gestión para Fábrica de Chipá"

## Contexto
Este repositorio es el prototipo (MVP) de un Trabajo Final de Grado que voy a **defender ante un tribunal universitario en pocos días**. El objetivo de tus cambios es que el prototipo **se vea profesional y funcione sin fallas durante una demo en vivo**. No es reescribirlo ni cambiar su arquitectura.

El proyecto tiene dos niveles de diseño: una arquitectura "ideal" (con Whisper, Prophet, OR-Tools, React, AWS) que NO se implementa acá, y este MVP, que valida la **integración** de los módulos con variantes simples. Tus mejoras son sobre el MVP.

## Regla de oro
- **Nunca dejes la app sin poder correr.** Después de cada cambio, verificá que arranca y que el flujo de demo sigue funcionando.
- **No cambies el stack ni agregues dependencias pesadas.** En particular: NO integrar Whisper, Prophet ni OR-Tools. Las tres variantes simples se mantienen; solo se pulen:
  - Voz → Web Speech API del navegador.
  - Predicción → modelo simple (Holt-Winters) sobre datos sintéticos, graficado con Chart.js.
  - Logística → redirección a Google Maps con las direcciones de las sucursales.
- **Cambios incrementales y reversibles.** Antes de un cambio grande, proponé un plan y esperá mi OK. Mostrame los diffs.

## Stack
- Backend: Django (Python) + base de datos MySQL.
- Frontend: plantillas HTML nativas de Django (no React). JavaScript vanilla para la voz. Chart.js para el gráfico de predicción.
- Roles de usuario: ADMIN y OPERARIO.

## Dominio (modelos principales — ajustá si los nombres reales difieren)
MateriaPrima · ProductoTerminado · Sucursal (con latitud/longitud) · Receta (relación 1-a-1 con el producto) · RecetaItem · OrdenProduccion · Lote · MovimientoMateriaPrima · MovimientoProducto · Despacho · DespachoItem · Usuario · Rol.

Reglas de negocio a respetar: una receta es 1-a-1 con su producto; confirmar una orden de producción genera un Lote, descuenta materia prima según la receta (BOM) y suma stock de producto terminado; un despacho descuenta stock del lote; los despachos siguen política FEFO (primero el que vence primero).

## Flujo de demo que SIEMPRE debe funcionar (no romper)
1. **Dashboard principal:** stock de materia prima, stock de productos terminados y métricas clave.
2. **Gestión de inventario:** registrar ingresos y mermas de materia prima.
3. **Registro por voz:** un botón activa la Web Speech API y rellena el formulario, pidiendo confirmación.
4. **Orden de producción:** crear una orden genera el lote, descuenta MP por receta y suma producto terminado.
5. **Dashboard de predicción:** Holt-Winters sobre datos sintéticos, mostrado en un gráfico Chart.js.

## Prioridades de mejora (en este orden)
1. **Robustez para la demo en vivo:** datos de ejemplo cargados (fixtures o comando de seed) para que ninguna pantalla esté vacía; manejo de estados vacíos; sin errores en consola; mensajes de éxito y de validación visibles.
2. **Pulido visual:** estética consistente y profesional (tipografía, espaciado, tarjetas, jerarquía visual), dashboard claro. Paleta sugerida para alinear con las diapositivas: base petróleo/teal (#0F3A3D, #2E8B83) con acento ámbar (#E0A030) sobre fondos claros.
3. **UX de los tres módulos simples:** feedback claro en el registro por voz (qué entendió, confirmación); gráfico de predicción legible con etiquetas y leyenda; redirección a Google Maps que incluya todas las paradas.
4. **Detalles que lucen en la demo:** breadcrumbs/navegación clara, mensajes de confirmación, validaciones visibles (por ejemplo, el Operario que intenta una URL de Admin recibe 403; el stock que se actualiza al registrar un movimiento).

## Comandos (ajustá a tu proyecto)
- Correr el servidor: `python manage.py runserver`
- Migraciones: `python manage.py makemigrations && python manage.py migrate`
- Crear superusuario: `python manage.py createsuperuser`
- Cargar datos sintéticos / de ejemplo: `python manage.py <tu_comando_o_script>`

## Convenciones
- La interfaz va en español.
- No borres funcionalidades existentes sin avisar.
- No subas secretos al repo (credenciales de BD, claves de API).
- Trabajá sobre la rama de mejoras; no toques `main`/`master` directamente.