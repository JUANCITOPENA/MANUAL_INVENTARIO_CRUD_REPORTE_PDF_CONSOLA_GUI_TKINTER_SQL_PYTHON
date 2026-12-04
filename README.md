# 📦 MANUAL_INVENTARIO_CRUD_REPORTE_PDF_CONSOLA_GUI_TKINTER_SQL_PYTHON

![SQL Server](https://img.shields.io/badge/Microsoft%20SQL%20Server-192.168.2.22%3A1433-CC2927?style=for-the-badge&logo=microsoftsqlserver&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter%20%2F%20ttk-00E5FF?style=for-the-badge)
![ReportLab](https://img.shields.io/badge/PDF-ReportLab%20Engine-F59E0B?style=for-the-badge)
![Manual Web](https://img.shields.io/badge/Manual%20Web-HTML5%20%2B%20Bootstrap%205.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)

> **Sistema Integral de Control de Inventario (Entradas, Salidas, CRUD Dual y Reportes PDF Versionados)**  
> **Autor:** Ing. Juancito Peña Vizcaíno (`@JuancitoDevV`)

---

## 📋 Tabla de Contenidos

1. [Descripción General](#-descripción-general)
2. [Arquitectura y Stack Tecnológico](#-arquitectura-y-stack-tecnológico)
3. [Estructura del Proyecto](#-estructura-del-proyecto)
4. [Requisitos e Instalación Paso a Paso](#-requisitos-e-instalación-paso-a-paso)
5. [Configuración de SQL Server, Red y Puerto 1433](#-configuración-de-sql-server-red-y-puerto-1433)
6. [Modelo Relacional de Base de Datos (`ControlInventarioDB`)](#-modelo-relacional-de-base-de-datos-controlinventariodb)
7. [Guía de Uso: Aplicación de Consola (`app_consola.py`)](#-guía-de-uso-aplicación-de-consola-app_consolapy)
8. [Guía de Uso: Interfaz Gráfica Tkinter (`app_tkinter.py`)](#-guía-de-uso-interfaz-gráfica-tkinter-app_tkinterpy)
9. [Reportes Ejecutivos en PDF Versionados](#-reportes-ejecutivos-en-pdf-versionados)
10. [Hoja de Ruta y Mejoras Futuras](#-hoja-de-ruta-y-mejoras-futuras)

---

## 🎯 Descripción General

Este proyecto implementa una solución completa **cliente-servidor** para el control de inventario de almacén, integrando una base de datos normalizada en **Microsoft SQL Server** con dos clientes desarrollados en **Python** (interfaz de línea de comandos e interfaz gráfica de escritorio en **Tkinter**) y un **Manual Técnico Interactivo en HTML5**.

### Características Clave

* **Integridad Transaccional (ACID):** Registro de entradas y salidas mediante el procedimiento almacenado `dbo.sp_RegistrarMovimiento` con bloqueos de concurrencia (`UPDLOCK, ROWLOCK`) que impiden saldos negativos.
* **Flujos Separados por Intención (UI/UX):**
  * **Modo `ENTRADA`:** Captura completa de atributos (`SKU`, `Nombre`, `Categoría`, `Almacén`, `Precio`, `Cantidad`, `Stock Mínimo`, `Referencia`), suma automática si el producto existe o alta limpia si es nuevo, y edición de entradas previas por `MovimientoId` o `SKU`.
  * **Modo `SALIDA`:** Selección rápida del producto con cálculo en tiempo real del stock disponible y stock resultante antes de confirmar el despacho.
* **Recuperación Inteligente de SKU Duplicado:** Si se ingresa un `SKU` ya existente al crear un artículo nuevo, el sistema **no borra** los datos ya capturados; conserva el formulario y solicita únicamente corregir el `SKU`.
* **Reportes PDF Auditables:** Exportación automática en formato horizontal con marca de tiempo (`_YYYYMMDD_HHMMSS`) para conservar el historial sin sobrescribir archivos previos.

---

## 🧱 Arquitectura y Stack Tecnológico

| Capa | Tecnología | Función en el Sistema |
| :--- | :--- | :--- |
| **Base de Datos** | Microsoft SQL Server (T-SQL) | 4 tablas relacionales, restricciones `PK/FK/CHECK`, índices, 3 vistas de reporte y SP transaccional. |
| **Acceso a Datos** | Python 3.10+ & `pyodbc` | Conexión segura mediante `ODBC Driver 17 for SQL Server` y consultas parametrizadas (`?`). |
| **Interfaz CLI** | Python Standard I/O | Menú interactivo de consola para operaciones rápidas, pruebas y generación de PDFs. |
| **Interfaz GUI** | Tkinter & `ttk` | Aplicación de escritorio con tema oscuro, pestañas `Notebook` (`ENTRADA` / `SALIDA`) y tabla `Treeview`. |
| **Reportería** | `ReportLab` | Generación programática de documentos PDF con tablas estilizadas, totales y semáforo de stock. |
| **Documentación Web** | HTML5, CSS3, Bootstrap 5.3, Prism.js | Manual interactivo responsivo con resaltado de sintaxis, diagrama ER y descarga directa de scripts. |

---

## 📁 Estructura del Proyecto

```text
MANUAL_INVENTARIO_CRUD_REPORTE_PDF_CONSOLA_GUI_TKINTER_SQL_PYTHON/
│
├── ControlInventarioDB.sql                                          # Script maestro SQL Server (BD, tablas, datos, SP, vistas y login)
├── app_consola.py                                                   # Cliente CRUD de consola + generación de 2 PDFs
├── app_tkinter.py                                                   # Cliente gráfico Tkinter con pestañas ENTRADA / SALIDA + PDFs
├── MANUAL_INVENTARIO_CRUD_REPORTE_PDF_CONSOLA_GUI_TKINTER_SQL_PYTHON.html # Manual técnico web interactivo
├── MANUAL_INVENTARIO_CRUD_REPORTE_PDF_CONSOLA_GUI_TKINTER_SQL_PYTHON.txt  # Guía completa unificada en texto plano
└── README.md                                                        # Documentación principal del repositorio
```

---

## ⚙️ Requisitos e Instalación Paso a Paso

### 1. Software Base y Enlaces Oficiales

1. **Microsoft SQL Server & SSMS (SQL Server Management Studio):**
   * Descargar SQL Server: <https://www.microsoft.com/es-es/sql-server/sql-server-downloads>
   * Descargar SSMS: <https://learn.microsoft.com/es-es/ssms/install/install>
2. **Driver ODBC para SQL Server (Obligatorio):**
   * Descargar Microsoft ODBC Driver 17 for SQL Server (x64): <https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server>
3. **Python 3.10 o superior:**
   * Descargar Python: <https://www.python.org/downloads/> *(marcar **Add python.exe to PATH** durante la instalación)*.

### 2. Instalación de Dependencias Python

Ejecuta en PowerShell o Terminal:

```bash
pip install pyodbc reportlab
```

Verifica que todas las librerías (incluido `tkinter`) estén operativas:

```bash
python -c "import pyodbc, reportlab, tkinter; print('ENTORNO LISTO')"
```

---

## 🌐 Configuración de SQL Server, Red y Puerto 1433

Para conectar los clientes Python hacia el servidor remoto configurado en este proyecto:

* **Servidor / IP:** `192.168.2.22`
* **Puerto TCP:** `1433`
* **Base de Datos:** `ControlInventarioDB`
* **Usuario SQL:** `JUANCITO`
* **Contraseña:** `123456`

### Checklist de Habilitación en el Servidor

1. **Modo Mixto:** En SSMS → *Propiedades del Servidor → Security*, activar **SQL Server and Windows Authentication mode**.
2. **Conexiones Remotas:** En *Propiedades del Servidor → Connections*, marcar **Allow remote connections to this server**.
3. **Protocolo TCP/IP:** En *SQL Server Configuration Manager → SQL Server Network Configuration → Protocols*, habilitar **TCP/IP**, asignar `1433` en *IPAll → TCP Port* y reiniciar el servicio **SQL Server**.
4. **Firewall de Windows:** Crear una regla de entrada permitiendo el puerto **TCP 1433** (y **UDP 1434** si se utilizan instancias con nombre).
5. **Ejecutar el Script SQL:** Abrir `ControlInventarioDB.sql` en SSMS y ejecutarlo completo (`F5`). Esto crea automáticamente la base de datos, las tablas, los registros de prueba y el usuario `JUANCITO` con permisos sobre `ControlInventarioDB`.

---

## 🗄️ Modelo Relacional de Base de Datos (`ControlInventarioDB`)

La base de datos está normalizada en **4 tablas principales** y **3 vistas de reporte**:

### Tablas

1. **`dbo.Categorias` (8 registros iniciales):** Catálogo único de categorías (`Electrónica`, `Cómputo`, `Oficina`, `Bebidas`, `Alimentos Secos`, `Limpieza`, `Ferretería`, `Higiene Personal`).
2. **`dbo.Almacenes` (2 registros iniciales):** Ubicaciones físicas (`ALM-01` Almacén Principal y `ALM-02` Almacén Secundario).
3. **`dbo.Productos` (20 registros iniciales):** Artículos con `SKU` único, claves foráneas `CategoriaId` y `AlmacenId`, `PrecioUnitario`, `StockActual` y `StockMinimo` protegidos por restricciones `CHECK (>= 0)`.
4. **`dbo.MovimientosInventario` (5 Entradas + 10 Salidas iniciales):** Historial auditable con `TipoMovimiento` (`'ENTRADA'` o `'SALIDA'`), `Cantidad`, `CostoUnitario`, `Referencia`, `Observacion` y `FechaMovimiento`.

### Vistas de Reporte

* `dbo.vw_ReporteInventarioActual`: Existencias, valoración monetaria (`StockActual * PrecioUnitario`) y estado (`NORMAL`, `BAJO STOCK`, `SIN STOCK`).
* `dbo.vw_ReporteMovimientosDetalle`: Kardex cronológico completo de entradas y salidas con monto total por operación.
* `dbo.vw_ReporteResumenPorCategoria`: Consolidado de productos, unidades en stock, total de entradas, total de salidas y valor total por categoría.

---

## 💻 Guía de Uso: Aplicación de Consola (`app_consola.py`)

Ejecuta el cliente de terminal con:

```bash
python app_consola.py
```

### Opciones del Menú Principal

* **`1` — Listar productos:** Muestra ID, SKU, nombre, categoría, precio y stock actual.
* **`2` — Registrar ENTRADA:** Captura todos los campos. Si el SKU ya existe al crear un artículo nuevo, conserva los datos ingresados y pide únicamente un nuevo SKU.
* **`3` — Actualizar ENTRADA:** Busca una entrada por `MovimientoId` o `SKU`, actualiza cantidad/costo/referencia y ajusta automáticamente la diferencia en `Productos.StockActual`.
* **`4` — Registrar SALIDA:** Selecciona producto por ID o SKU, valida existencias disponibles y descuenta el stock.
* **`5` — Eliminar producto:** Elimina productos sin movimientos históricos asociados.
* **`6 / 7 / 8` — Generar Reportes PDF:** Exporta el Reporte 01, el Reporte 02 o ambos con sello de fecha y hora.

---

## 🖥️ Guía de Uso: Interfaz Gráfica Tkinter (`app_tkinter.py`)

Ejecuta la aplicación de escritorio con:

```bash
python app_tkinter.py
```

### Distribución de la Interfaz

* **Barra Superior:** Muestra los parámetros de conexión activos y contiene los botones directos **PDF 1: Inventario Actual** y **PDF 2: Kardex & Categorías**.
* **Panel Izquierdo (`Notebook` con 2 pestañas):**
  * **Pestaña `ENTRADA`:** Formulario completo para registrar entradas nuevas o existentes, actualizar entradas previas por SKU/ID, eliminar productos sin movimientos y limpiar campos.
  * **Pestaña `SALIDA`:** Selector desplegable de producto, indicador de stock disponible, campo de cantidad a sacar con cálculo en vivo del stock resultante y confirmación de salida.
* **Panel Derecho (`Treeview`):** Tabla interactiva con filtro de búsqueda instantánea por `SKU`, `Nombre` o `Categoría` y sincronización automática al hacer clic sobre cualquier fila.

---

## 📄 Reportes Ejecutivos en PDF Versionados

Cada exportación concatena la fecha y hora exacta de emisión (`_YYYYMMDD_HHMMSS`) para mantener trazabilidad histórica:

1. **`Reporte_01_Inventario_Actual_YYYYMMDD_HHMMSS.pdf`**  
   Listado completo de productos activos, almacén asignado, existencias actuales, stock mínimo, precio unitario, valor total de venta y estado de alerta de reposición.
2. **`Reporte_02_Kardex_Movimientos_y_Categorias_YYYYMMDD_HHMMSS.pdf`**  
   Documento de dos páginas con el detalle cronológico de movimientos de entrada/salida (Página 1) y el resumen financiero y operativo consolidado por categoría (Página 2).

---

## 🚀 Hoja de Ruta y Mejoras Futuras

* **Alertas Visuales en GUI:** Resaltar filas en el `Treeview` de Tkinter cuando `StockActual <= StockMinimo`.
* **Transferencias entre Almacenes:** Implementar `dbo.sp_TransferirAlmacen` para mover mercancía entre `ALM-01` y `ALM-02` en una sola transacción.
* **Autenticación y Roles de Usuario:** Añadir tabla `dbo.Usuarios` con contraseñas cifradas (`bcrypt`) para auditar qué operador registra cada movimiento.
* **Exposición API REST & BI:** Conectar las vistas SQL a **Power BI Desktop** o exponer los procedimientos almacenados mediante **FastAPI**.

---

**Desarrollado por Ing. Juancito Peña Vizcaíno (`@JuancitoDevV`)**
