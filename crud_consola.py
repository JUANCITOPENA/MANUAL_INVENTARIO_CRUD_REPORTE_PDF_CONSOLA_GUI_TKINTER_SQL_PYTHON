"""
================================================================================
MÓDULO      : crud_consola.py
AUTOR       : Ing. Juancito Peña Vizcaíno
DESCRIPCIÓN : Consola de inventario con flujo claro:
              - ENTRADA: captura completa, corrección inmediata de SKU duplicado
                sin perder datos, y actualización de entradas por ID/SKU.
              - SALIDA: selección de producto, vista previa de stock restante y
                descuento seguro en SQL Server.
              - 2 Reportes PDF con marca de tiempo (YYYYMMDD_HHMMSS).
================================================================================
"""

import os
from datetime import datetime
import pyodbc
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    PageBreak,
)

DB_HOST = os.getenv("DB_HOST", "192.168.2.22")
DB_PORT = os.getenv("DB_PORT", "1433")
DB_NAME = os.getenv("DB_NAME", "ControlInventarioDB")
DB_USER = os.getenv("DB_USER", "JUANCITO")
DB_PASS = os.getenv("DB_PASS", "123456")
DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")


def obtener_conexion() -> pyodbc.Connection:
    conn_str = (
        f"DRIVER={{{DB_DRIVER}}};"
        f"SERVER={DB_HOST},{DB_PORT};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASS};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=10)


def construir_nombre_pdf(prefijo: str) -> str:
    return f"{prefijo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"


def generar_reporte_inventario_pdf(
    conn: pyodbc.Connection, salida_pdf: str | None = None
) -> str:
    archivo_destino = salida_pdf or construir_nombre_pdf("Reporte_01_Inventario_Actual")
    cur = conn.cursor()
    cur.execute("""
        SELECT SKU, Producto, Categoria, Almacen, StockActual, StockMinimo,
               PrecioUnitario, ValorTotalVenta, EstadoStock
        FROM dbo.vw_ReporteInventarioActual
        ORDER BY ProductoId
    """)
    filas = cur.fetchall()

    doc = SimpleDocTemplate(
        archivo_destino,
        pagesize=landscape(letter),
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        "Titulo1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A")
    )
    sub_style = ParagraphStyle(
        "Sub1", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569")
    )

    elementos = [
        Paragraph("REPORTE 01 — INVENTARIO ACTUAL Y VALORACIÓN DE STOCK", titulo_style),
        Paragraph(
            f"Servidor: {DB_HOST}:{DB_PORT} | BD: {DB_NAME} | Emitido: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Archivo: {archivo_destino}",
            sub_style,
        ),
        Spacer(1, 12),
    ]

    data = [
        ["SKU", "Producto", "Categoría", "Almacén", "Stock", "Mín.", "Precio", "Valor Venta", "Estado"]
    ]
    total_unidades = 0
    total_valor = 0.0
    for r in filas:
        s_val = int(r.StockActual)
        v_val = float(r.ValorTotalVenta)
        total_unidades += s_val
        total_valor += v_val
        data.append([
            r.SKU, r.Producto[:34], r.Categoria[:18], r.Almacen[:20],
            f"{s_val:,}", f"{int(r.StockMinimo):,}", f"${float(r.PrecioUnitario):,.2f}",
            f"${v_val:,.2f}", r.EstadoStock,
        ])
    data.append(["TOTAL", "", "", "", f"{total_unidades:,}", "", "", f"${total_valor:,.2f}", ""])

    tabla = Table(
        data,
        repeatRows=1,
        colWidths=[0.85 * inch, 2.50 * inch, 1.35 * inch, 1.50 * inch, 0.65 * inch, 0.55 * inch, 0.95 * inch, 1.10 * inch, 0.95 * inch],
    )
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (4, 1), (7, -1), "RIGHT"),
        ("ALIGN", (8, 1), (8, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    elementos.append(tabla)
    doc.build(elementos)
    return os.path.abspath(archivo_destino)


def generar_reporte_movimientos_pdf(
    conn: pyodbc.Connection, salida_pdf: str | None = None
) -> str:
    archivo_destino = salida_pdf or construir_nombre_pdf(
        "Reporte_02_Kardex_Movimientos_y_Categorias"
    )
    cur = conn.cursor()
    cur.execute("""
        SELECT MovimientoId, FechaMovimiento, TipoMovimiento, SKU, Producto,
               Categoria, Cantidad, CostoUnitario, MontoTotal, Referencia
        FROM dbo.vw_ReporteMovimientosDetalle
        ORDER BY MovimientoId
    """)
    movs = cur.fetchall()

    cur.execute("""
        SELECT Categoria, TotalProductos, UnidadesEnStock, TotalEntradas, TotalSalidas, ValorInventario
        FROM dbo.vw_ReporteResumenPorCategoria
        ORDER BY CategoriaId
    """)
    cats = cur.fetchall()

    doc = SimpleDocTemplate(
        archivo_destino,
        pagesize=landscape(letter),
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        "Titulo2", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A")
    )
    sec_style = ParagraphStyle(
        "Sec2", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#0369A1")
    )
    sub_style = ParagraphStyle(
        "Sub2", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569")
    )

    elementos = [
        Paragraph("REPORTE 02 — KARDEX DE MOVIMIENTOS Y RESUMEN POR CATEGORÍA", titulo_style),
        Paragraph(
            f"Servidor: {DB_HOST}:{DB_PORT} | BD: {DB_NAME} | Emitido: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Archivo: {archivo_destino}",
            sub_style,
        ),
        Spacer(1, 10),
        Paragraph("A) Detalle Cronológico de Entradas y Salidas", sec_style),
        Spacer(1, 6),
    ]

    mov_data = [
        ["ID", "Fecha", "Tipo", "SKU", "Producto", "Categoría", "Cant.", "Costo Unit.", "Monto Total", "Ref."]
    ]
    total_monto = 0.0
    for m in movs:
        monto = float(m.MontoTotal)
        total_monto += monto
        fecha_str = (
            m.FechaMovimiento.strftime("%Y-%m-%d %H:%M")
            if hasattr(m.FechaMovimiento, "strftime")
            else str(m.FechaMovimiento)[:16]
        )
        mov_data.append([
            str(m.MovimientoId), fecha_str, m.TipoMovimiento, m.SKU,
            m.Producto[:28], m.Categoria[:16], str(m.Cantidad),
            f"${float(m.CostoUnitario):,.2f}", f"${monto:,.2f}", m.Referencia or "-",
        ])
    mov_data.append(["TOTAL", "", "", "", "", "", "", "", f"${total_monto:,.2f}", ""])

    t_mov = Table(
        mov_data,
        repeatRows=1,
        colWidths=[0.40 * inch, 1.25 * inch, 0.80 * inch, 0.75 * inch, 2.05 * inch, 1.20 * inch, 0.55 * inch, 0.90 * inch, 0.95 * inch, 0.80 * inch],
    )
    t_mov.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0369A1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E0F2FE")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (6, 1), (8, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    elementos.append(t_mov)
    elementos.append(PageBreak())

    elementos.append(Paragraph("B) Resumen Consolidado por Categoría", sec_style))
    elementos.append(Spacer(1, 6))
    cat_data = [
        ["Categoría", "Productos", "Unidades Stock", "Total Entradas", "Total Salidas", "Valor Inventario"]
    ]
    for c in cats:
        cat_data.append([
            c.Categoria, str(c.TotalProductos), f"{int(c.UnidadesEnStock):,}",
            f"{int(c.TotalEntradas):,}", f"{int(c.TotalSalidas):,}", f"${float(c.ValorInventario):,.2f}",
        ])

    t_cat = Table(
        cat_data,
        repeatRows=1,
        colWidths=[2.3 * inch, 1.1 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch, 1.5 * inch],
    )
    t_cat.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    elementos.append(t_cat)
    doc.build(elementos)
    return os.path.abspath(archivo_destino)


def listar_productos(conn: pyodbc.Connection) -> None:
    cur = conn.cursor()
    cur.execute("""
        SELECT p.ProductoId, p.SKU, p.Nombre, c.Nombre AS Categoria, p.PrecioUnitario, p.StockActual
        FROM dbo.Productos p
        INNER JOIN dbo.Categorias c ON p.CategoriaId = c.CategoriaId
        ORDER BY p.ProductoId
    """)
    print("\n--- PRODUCTOS ACTUALES ---")
    for r in cur.fetchall():
        print(
            f"ID:{r.ProductoId:<3} | {r.SKU:<8} | {r.Nombre:<32} | "
            f"{r.Categoria:<16} | ${r.PrecioUnitario:>8.2f} | Stock:{r.StockActual}"
        )


def registrar_entrada(conn: pyodbc.Connection) -> None:
    """Captura todos los datos para ENTRADA; si el SKU ya existe al crear, corrige solo el SKU."""
    cur = conn.cursor()
    print("\n[ENTRADA] Llena todos los datos:")

    while True:
        sku = input("SKU (ej. PRD-021): ").strip().upper()
        if sku:
            break
        print("El SKU no puede estar vacío.")

    nombre = input("Nombre del producto: ").strip()
    categoria_id = int(input("CategoriaId (1 al 8): ").strip())
    almacen_id = int(input("AlmacenId (1 o 2) [Enter = 1]: ").strip() or "1")
    precio = float(input("Precio unitario: ").strip())
    cantidad = int(input("Cantidad de ENTRADA: ").strip())
    stock_min = int(input("Stock mínimo [Enter = 5]: ").strip() or "5")
    referencia = input("Referencia [opcional]: ").strip() or None

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que 0.")

    cur.execute("SELECT ProductoId FROM dbo.Productos WHERE SKU = ?", (sku,))
    row = cur.fetchone()

    if row:
        prod_id = int(row.ProductoId)
        cur.execute("""
            UPDATE dbo.Productos
            SET Nombre = ?, CategoriaId = ?, AlmacenId = ?, PrecioUnitario = ?,
                StockMinimo = ?, StockActual = StockActual + ?
            WHERE ProductoId = ?
        """, (nombre, categoria_id, almacen_id, precio, stock_min, cantidad, prod_id))
    else:
        while True:
            try:
                cur.execute("""
                    INSERT INTO dbo.Productos (
                        SKU, Nombre, CategoriaId, AlmacenId, PrecioUnitario, StockActual, StockMinimo
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (sku, nombre, categoria_id, almacen_id, precio, cantidad, stock_min))
                cur.execute("SELECT ProductoId FROM dbo.Productos WHERE SKU = ?", (sku,))
                prod_id = int(cur.fetchone().ProductoId)
                break
            except pyodbc.IntegrityError as exc:
                conn.rollback()
                if "UQ_Productos_SKU" in str(exc) or "2627" in str(exc):
                    print(f"\n[AVISO] El SKU '{sku}' ya existe. Tus demás datos siguen intactos.")
                    sku = input("Escribe un SKU nuevo para este mismo producto: ").strip().upper()
                else:
                    raise

    cur.execute("""
        INSERT INTO dbo.MovimientosInventario (
            ProductoId, AlmacenId, TipoMovimiento, Cantidad, CostoUnitario, Referencia, Observacion
        )
        VALUES (?, ?, 'ENTRADA', ?, ?, ?, ?)
    """, (prod_id, almacen_id, cantidad, precio, referencia, "Entrada desde consola"))
    conn.commit()
    print(f"Entrada de {cantidad} unidades registrada para '{sku}'.")


def actualizar_entrada(conn: pyodbc.Connection) -> None:
    """Busca una ENTRADA por ID de movimiento o SKU y actualiza cantidad/costo/referencia."""
    cur = conn.cursor()
    cur.execute("""
        SELECT TOP 15 m.MovimientoId, p.SKU, p.Nombre, m.Cantidad, m.CostoUnitario, m.Referencia
        FROM dbo.MovimientosInventario m
        INNER JOIN dbo.Productos p ON m.ProductoId = p.ProductoId
        WHERE m.TipoMovimiento = 'ENTRADA'
        ORDER BY m.MovimientoId DESC
    """)
    print("\n--- ÚLTIMAS ENTRADAS ---")
    for r in cur.fetchall():
        print(
            f"ID:{r.MovimientoId:<4} | SKU:{r.SKU:<8} | {r.Nombre[:26]:<26} | "
            f"Cant:{r.Cantidad:<4} | Costo:${float(r.CostoUnitario):>8.2f} | Ref:{r.Referencia or '-'}"
        )

    codigo = input("\nIngresa el ID de entrada o SKU: ").strip().upper()
    if codigo.isdigit():
        cur.execute("""
            SELECT m.MovimientoId, m.ProductoId, m.Cantidad, m.CostoUnitario, m.Referencia, p.SKU, p.Nombre
            FROM dbo.MovimientosInventario m
            INNER JOIN dbo.Productos p ON m.ProductoId = p.ProductoId
            WHERE m.MovimientoId = ? AND m.TipoMovimiento = 'ENTRADA'
        """, (int(codigo),))
    else:
        cur.execute("""
            SELECT TOP 1 m.MovimientoId, m.ProductoId, m.Cantidad, m.CostoUnitario, m.Referencia, p.SKU, p.Nombre
            FROM dbo.MovimientosInventario m
            INNER JOIN dbo.Productos p ON m.ProductoId = p.ProductoId
            WHERE p.SKU = ? AND m.TipoMovimiento = 'ENTRADA'
            ORDER BY m.MovimientoId DESC
        """, (codigo,))

    mov = cur.fetchone()
    if not mov:
        print("No se encontró esa entrada.")
        return

    mov_id = int(mov.MovimientoId)
    prod_id = int(mov.ProductoId)
    cant_ant = int(mov.Cantidad)
    print(f"Editando Entrada #{mov_id} [{mov.SKU} - {mov.Nombre}] | Cantidad actual: {cant_ant}")

    nueva_cant = int(input(f"Nueva cantidad [{cant_ant}]: ").strip() or str(cant_ant))
    nuevo_costo = float(input(f"Nuevo costo [{float(mov.CostoUnitario):.2f}]: ").strip() or str(mov.CostoUnitario))
    nueva_ref = input(f"Nueva referencia [{mov.Referencia or ''}]: ").strip() or mov.Referencia

    if nueva_cant <= 0:
        raise ValueError("La cantidad debe ser mayor que 0.")

    diff = nueva_cant - cant_ant
    cur.execute("""
        UPDATE dbo.MovimientosInventario
        SET Cantidad = ?, CostoUnitario = ?, Referencia = ?
        WHERE MovimientoId = ?
    """, (nueva_cant, nuevo_costo, nueva_ref, mov_id))
    cur.execute("""
        UPDATE dbo.Productos
        SET StockActual = StockActual + ?
        WHERE ProductoId = ?
    """, (diff, prod_id))
    conn.commit()
    print(f"Entrada #{mov_id} actualizada (ajuste de stock: {diff:+d}).")


def registrar_salida(conn: pyodbc.Connection) -> None:
    """Elige el producto y registra cuántas unidades salen."""
    listar_productos(conn)
    clave = input("\nElige el ID o SKU del producto a sacar: ").strip().upper()
    cur = conn.cursor()

    if clave.isdigit():
        cur.execute(
            "SELECT ProductoId, SKU, Nombre, AlmacenId, PrecioUnitario, StockActual FROM dbo.Productos WHERE ProductoId = ?",
            (int(clave),),
        )
    else:
        cur.execute(
            "SELECT ProductoId, SKU, Nombre, AlmacenId, PrecioUnitario, StockActual FROM dbo.Productos WHERE SKU = ?",
            (clave,),
        )

    prod = cur.fetchone()
    if not prod:
        print("Producto no encontrado.")
        return

    stock_disp = int(prod.StockActual)
    print(f"Producto: [{prod.SKU}] {prod.Nombre} | Stock disponible: {stock_disp}")
    cantidad = int(input("Cantidad a sacar: ").strip())
    referencia = input("Referencia [opcional]: ").strip() or None

    if cantidad <= 0 or cantidad > stock_disp:
        raise ValueError(f"Cantidad inválida. Stock disponible: {stock_disp}.")

    cur.execute(
        "EXEC dbo.sp_RegistrarMovimiento ?, ?, 'SALIDA', ?, ?, ?, ?",
        (int(prod.ProductoId), int(prod.AlmacenId), cantidad, float(prod.PrecioUnitario), referencia, "Salida desde consola"),
    )
    conn.commit()
    print(f"Salida registrada: -{cantidad} unidades de [{prod.SKU}]. Stock restante: {stock_disp - cantidad}.")


def eliminar_producto(conn: pyodbc.Connection) -> None:
    listar_productos(conn)
    prod_id = int(input("ID del producto a eliminar: ").strip())
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM dbo.Productos WHERE ProductoId = ?", (prod_id,))
        conn.commit()
        print(f"Filas eliminadas: {cur.rowcount}")
    except pyodbc.IntegrityError:
        conn.rollback()
        print("No se puede eliminar: el producto tiene movimientos registrados.")


def menu_principal() -> None:
    try:
        conn = obtener_conexion()
    except Exception as exc:
        print(f"Error conectando a {DB_HOST}:{DB_PORT} -> {exc}")
        return

    with conn:
        while True:
            print("\n==============================================")
            print("  SISTEMA DE INVENTARIO (CONSOLA + PDF)")
            print("==============================================")
            print("1. Listar productos")
            print("2. Registrar ENTRADA (llenar todo)")
            print("3. Actualizar ENTRADA (por ID o SKU)")
            print("4. Registrar SALIDA (elegir producto y sacar)")
            print("5. Eliminar producto")
            print("6. Generar Reporte PDF 01 (Inventario Actual)")
            print("7. Generar Reporte PDF 02 (Kardex y Categorías)")
            print("8. Generar AMBOS Reportes PDF")
            print("0. Salir")
            op = input("Seleccione una opción: ").strip()

            try:
                if op == "1":
                    listar_productos(conn)
                elif op == "2":
                    registrar_entrada(conn)
                elif op == "3":
                    actualizar_entrada(conn)
                elif op == "4":
                    registrar_salida(conn)
                elif op == "5":
                    eliminar_producto(conn)
                elif op == "6":
                    print("PDF 1 generado en:\n", generar_reporte_inventario_pdf(conn))
                elif op == "7":
                    print("PDF 2 generado en:\n", generar_reporte_movimientos_pdf(conn))
                elif op == "8":
                    print("PDF 1 generado en:\n", generar_reporte_inventario_pdf(conn))
                    print("PDF 2 generado en:\n", generar_reporte_movimientos_pdf(conn))
                elif op == "0":
                    break
                else:
                    print("Opción inválida.")
            except Exception as exc:
                conn.rollback()
                print(f"Ocurrió un error: {exc}")


if __name__ == "__main__":
    menu_principal()