# Sistema de Gestión de Producción y Stock con IA (MVP)
### Trabajo Final de Grado — Prototipo Funcional

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Django-5.0-092E20?logo=django&logoColor=white" alt="Django" />
  <img src="https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white" alt="MySQL" />
  <img src="https://img.shields.io/badge/Google_Cloud-Speech_to_Text-4285F4?logo=googlecloud&logoColor=white" alt="Google Cloud" />
</p>

<p align="center">
  <strong>MVP con módulos de Gestión, Logística y Reconocimiento de Voz profesionalizados para el TFG.</strong><br>
  Este repositorio contiene el prototipo funcional evaluable por los docentes.
</p>

---

## 📌 Descripción General

Este proyecto implementa un sistema de gestión de stock, producción y logística, potenciado con módulos de Inteligencia Artificial diseñados para validar la viabilidad técnica en una PYME alimenticia:

* 🎤 **Control por voz:** Integración con **Google Speech-to-Text** para carga de datos "manos libres".
* 📈 **Predicción de demanda:** Módulo de análisis basado en **Holt-Winters / SARIMA** (sobre datos sintéticos).
* 🚚 **Logística:** Asistente de ruteo con generación de enlaces optimizados a **Google Maps**.
* 🧾 **Gestión Integral:** ABM completo de materias primas, productos, sucursales y órdenes de producción.
* 🎨 **Interfaz:** Diseño responsivo y moderno basado en Bootstrap 5 + AdminLTE.

---

## 📚 Tabla de Contenidos

1.  [Prerrequisitos](#-prerrequisitos)
2.  [Instalación y Configuración](#-instalación-y-configuración)
    * [Clonar Repositorio](#1-clonar-el-repositorio)
    * [Entorno Virtual](#2-crear-entorno-virtual)
    * [Dependencias](#3-instalar-dependencias)
    * [Base de Datos](#4-configurar-base-de-datos-mysql)
    * [Variables de Entorno](#5-crear-archivo-env)
3.  [Ejecución del Proyecto](#-ejecución-del-proyecto)
4.  [Guía de Uso: Módulo de Voz](#-probar-el-módulo-de-voz)
5.  [Solución de Problemas](#-solución-de-problemas-comunes)
6.  [Notas para Evaluadores](#-notas-para-profesores)

---

## 🔧 Prerrequisitos

Asegúrese de tener instaladas las siguientes herramientas antes de comenzar:

| Herramienta | Versión Requerida | Descripción |
| :--- | :--- | :--- |
| **Git** | Latest | Para la clonación del repositorio. |
| **Python** | 3.8 o superior | Lenguaje base del backend. |
| **MySQL Server** | 8.0+ | Motor de base de datos del MVP. |
| **Navegador** | Chrome / Edge | Requerido para la compatibilidad con la API de micrófono. |
| **ffmpeg** | (Opcional) | Solo necesario si se desea testear archivos de audio locales. |

---

## 📥 Instalación y Configuración

### 1. Clonar el Repositorio

Abra su terminal y ejecute:

```bash
git clone [https://github.com/TU_USUARIO/TU_REPO.git](https://github.com/TU_USUARIO/TU_REPO.git)
cd TU_REPO
```

### 2. Crear Entorno Virtual

Se recomienda aislar las dependencias del proyecto.

**En Windows:**
```bash
python -m venv venv
.\venv\Scripts\activate
En macOS / Linux:

python3 -m venv venv
source venv/bin/activate
```
Debería ver (venv) al inicio de su línea de comandos.

### 3. Instalar Dependencias
```bash
pip install -r requirements.txt
```
### 4. Configurar Base de Datos MySQL
Ingrese a su cliente de MySQL (Workbench, DBeaver o terminal) y ejecute:

```bash
CREATE DATABASE fabrica_chipa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
### 5. Crear Archivo .env
Cree un archivo llamado .env en la raíz del proyecto (al mismo nivel que manage.py) y pegue el siguiente contenido:

```bash
# Configuración de Django
DEBUG=True
SECRET_KEY=clave_secreta_local_para_desarrollo

# Configuración de Base de Datos
DB_NAME=fabrica_chipa
DB_USER=tu_usuario_mysql
DB_PASSWORD=tu_password_mysql
DB_HOST=localhost
DB_PORT=3306

# API Key - Google Speech-to-Text
GOOGLE_SPEECH_API_KEY=SOLICITAR_AL_AUTOR
[!IMPORTANT] ⚠️ La API KEY de voz no está incluida en el repositorio por seguridad. Por favor, solicítela directamente al alumno autor del TFG para poder probar el módulo de reconocimiento de voz.
```

## 🚀 Ejecución del Proyecto
1. Aplicar Migraciones
Genere las tablas en la base de datos:

```bash
python manage.py migrate
```
2. Crear Superusuario
Cree una cuenta administrativa para acceder al sistema:

```bash
python manage.py createsuperuser
```
Recomendado para pruebas: Usuario: admin / Contraseña: admin123

3. Levantar el Servidor
```bash
python manage.py runserver
```
Acceda al sistema en su navegador: 👉 http://127.0.0.1:8000/

## 🎤 Probar el Módulo de Voz
El sistema permite la carga de datos mediante dictado. Siga estos pasos para validarlo:

Requisitos: Conceder permiso al micrófono en el navegador y tener la GOOGLE_SPEECH_API_KEY configurada.

Navegación: Ir a Materia Prima → Crear o Producción → Crear.

Acción:

Haga click en el botón del micrófono 🎤.

Dicte una orden clara, por ejemplo:

"Ingresar 10 kilos de harina 0000" "Producir 5 bolsas de chipa tradicional"

Resultado: El sistema procesará el audio y completará automáticamente los campos de cantidad, unidad y producto.

## 🛠 Solución de Problemas Comunes
<details> <summary><strong>❌ Error: “No module named MySQLdb”</strong></summary>

Es posible que falten los binarios de conexión. Intente instalar el cliente:

```bash
pip install mysqlclient
```
Si falla en Windows, puede intentar como alternativa:

```bash
pip install pymysql
```
</details>

<details> <summary><strong>❌ Error: “Access denied for user”</strong></summary>

Verifique que los valores en su archivo .env coincidan con su instalación local de MySQL:
```bash
DB_USER

DB_PASSWORD

DB_PORT (Por defecto es 3306)
```
</details>

<details> <summary><strong>❌ El micrófono no funciona o no transcribe</strong></summary>

Verifique que el navegador (Chrome/Edge) tenga permisos para acceder al micrófono (icono de candado en la barra de direcciones).

Abra la consola del navegador (F12) para ver si hay errores de JS.

Asegúrese de haber pegado la GOOGLE_SPEECH_API_KEY correcta en el archivo .env.

</details>

## 📄 Notas para Profesores
Simulación de IA: El módulo de predicción de demanda utiliza datos sintéticos y algoritmos estadísticos estándar para fines demostrativos; no realiza un re-entrenamiento de modelos en tiempo real.

Logística: La funcionalidad de ruteo genera enlaces dinámicos a Google Maps basados en las direcciones de las sucursales seleccionadas.

Evaluación: La interfaz ha sido diseñada para ser intuitiva y permitir una evaluación fluida de las funcionalidades core sin necesidad de configuraciones complejas de infraestructura.