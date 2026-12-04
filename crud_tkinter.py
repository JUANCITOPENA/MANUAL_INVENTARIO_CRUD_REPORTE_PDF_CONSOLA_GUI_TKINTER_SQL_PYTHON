"""
================================================================================
MÓDULO      : crud_tkinter.py
AUTOR       : Ing. Juancito Peña Vizcaíno
DESCRIPCIÓN : Interfaz gráfica Tkinter/ttk con UI/UX separada por pestañas
              (ENTRADA y SALIDA), vista previa de stock en salida, corrección
              de SKU sin perder datos, actualización de entrada y 2 PDFs
              versionados por fecha y hora.
================================================================================
"""

import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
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


def exportar_pdf_inventario(salida_pdf: str | None = None) -> str:
    archivo_destino = salida_pdf or construir_nombre_pdf("Reporte_01_Inventario_Actual")
    with obtener_conexion() as conn:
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
        "T1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A")
    )
    sub_style = ParagraphStyle(
        "S1", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569")
    )

    elementos = [
        Paragraph("REPORTE 01 — INVENTARIO ACTUAL Y VALORACIÓN", titulo_style),
        Paragraph(
            f"Servidor: {DB_HOST}:{DB_PORT} | BD: {DB_NAME} | Emitido: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Archivo: {archivo_destino}",
            sub_style,
        ),
        Spacer(1, 10),
    ]

    data = [
        ["SKU", "Producto", "Categoría", "Almacén", "Stock", "Mín.", "Precio", "Valor Venta", "Estado"]
    ]
    total_stock = 0
    total_valor = 0.0
    for r in filas:
        s_val = int(r.StockActual)
        v_val = float(r.ValorTotalVenta)
        total_stock += s_val
        total_valor += v_val
        data.append([
            r.SKU, r.Producto[:34], r.Categoria[:18], r.Almacen[:20],
            f"{s_val:,}", f"{int(r.StockMinimo):,}", f"${float(r.PrecioUnitario):,.2f}",
            f"${v_val:,.2f}", r.EstadoStock,
        ])
    data.append(["TOTAL", "", "", "", f"{total_stock:,}", "", "", f"${total_valor:,.2f}", ""])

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


def exportar_pdf_movimientos_categorias(salida_pdf: str | None = None) -> str:
    archivo_destino = salida_pdf or construir_nombre_pdf(
        "Reporte_02_Kardex_Movimientos_y_Categorias"
    )
    with obtener_conexion() as conn:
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
        "T2", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A")
    )
    sec_style = ParagraphStyle(
        "Sec2", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#0369A1")
    )
    sub_style = ParagraphStyle(
        "S2", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569")
    )

    elementos = [
        Paragraph("REPORTE 02 — KARDEX DE MOVIMIENTOS Y RESUMEN POR CATEGORÍA", titulo_style),
        Paragraph(
            f"Servidor: {DB_HOST}:{DB_PORT} | BD: {DB_NAME} | Emitido: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Archivo: {archivo_destino}",
            sub_style,
        ),
        Spacer(1, 8),
        Paragraph("A) Movimientos de Entrada y Salida", sec_style),
        Spacer(1, 4),
    ]

    mov_data = [
        ["ID", "Fecha", "Tipo", "SKU", "Producto", "Categoría", "Cant.", "Costo", "Monto", "Ref."]
    ]
    total_monto = 0.0
    for m in movs:
        monto = float(m.MontoTotal)
        total_monto += monto
        f_str = (
            m.FechaMovimiento.strftime("%Y-%m-%d %H:%M")
            if hasattr(m.FechaMovimiento, "strftime")
            else str(m.FechaMovimiento)[:16]
        )
        mov_data.append([
            str(m.MovimientoId), f_str, m.TipoMovimiento, m.SKU,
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

    elementos.append(Paragraph("B) Resumen por Categoría", sec_style))
    elementos.append(Spacer(1, 4))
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


class AppInventarioGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Control de Inventario — {DB_HOST}:{DB_PORT} ({DB_NAME})")
        self.geometry("1220x700")
        self.minsize(1020, 620)

        self.bg_main = "#090B10"
        self.bg_card = "#111622"
        self.bg_input = "#182032"
        self.fg_text = "#F1F5F9"
        self.fg_muted = "#94A3B8"
        self.accent = "#00E5FF"
        self.success = "#10B981"
        self.danger = "#EF4444"
        self.gold = "#F59E0B"

        self.configure(bg=self.bg_main)
        self.selected_id: int | None = None
        self.cat_map: dict[str, int] = {}
        self.alm_map: dict[str, int] = {}
        self.prod_info: dict[str, dict] = {}

        self._config_styles()
        self._build_ui()
        self._load_catalogs()
        self._load_products()

    def _config_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Main.TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card)
        style.configure("TNotebook", background=self.bg_card, borderwidth=0)
        style.configure("TNotebook.Tab", background=self.bg_input, foreground=self.fg_muted, padding=(14, 7), font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", self.bg_card)], foreground=[("selected", self.accent)])
        style.configure("Title.TLabel", background=self.bg_main, foreground=self.fg_text, font=("Segoe UI", 17, "bold"))
        style.configure("Sub.TLabel", background=self.bg_main, foreground=self.fg_muted, font=("Segoe UI", 9))
        style.configure("Lbl.TLabel", background=self.bg_card, foreground=self.fg_text, font=("Segoe UI", 10, "bold"))
        style.configure("Info.TLabel", background=self.bg_card, foreground=self.accent, font=("Segoe UI", 10, "bold"))
        style.configure("TEntry", fieldbackground=self.bg_input, foreground=self.fg_text, insertcolor=self.accent, padding=5)
        style.configure("TCombobox", fieldbackground=self.bg_input, background=self.bg_input, foreground=self.fg_text, padding=4)
        style.configure("Cyan.TButton", background=self.accent, foreground="#05080F", font=("Segoe UI", 10, "bold"), padding=(10, 6))
        style.configure("Green.TButton", background=self.success, foreground="#05080F", font=("Segoe UI", 10, "bold"), padding=(10, 6))
        style.configure("Red.TButton", background=self.danger, foreground="#FFFFFF", font=("Segoe UI", 10, "bold"), padding=(10, 6))
        style.configure("Gold.TButton", background=self.gold, foreground="#05080F", font=("Segoe UI", 9, "bold"), padding=(10, 6))
        style.configure("Gray.TButton", background=self.bg_input, foreground=self.fg_text, font=("Segoe UI", 9), padding=(10, 6))
        style.configure("Treeview", background=self.bg_card, foreground=self.fg_text, fieldbackground=self.bg_card, rowheight=27, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=self.bg_input, foreground=self.accent, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#1E3A5F")])

    def _build_ui(self) -> None:
        top = ttk.Frame(self, style="Main.TFrame", padding=(18, 12, 18, 6))
        top.pack(fill="x")

        left_t = ttk.Frame(top, style="Main.TFrame")
        left_t.pack(side="left")
        ttk.Label(left_t, text="CONTROL DE INVENTARIO — ENTRADA & SALIDA", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left_t, text=f"Servidor: {DB_HOST}:{DB_PORT} | BD: {DB_NAME} | Usuario: {DB_USER}", style="Sub.TLabel").pack(anchor="w")

        right_t = ttk.Frame(top, style="Main.TFrame")
        right_t.pack(side="right")
        ttk.Button(right_t, text="PDF 1: Inventario Actual", style="Gold.TButton", command=self._on_pdf_1).pack(side="left", padx=4)
        ttk.Button(right_t, text="PDF 2: Kardex & Categorías", style="Gold.TButton", command=self._on_pdf_2).pack(side="left", padx=4)

        main = ttk.Frame(self, style="Main.TFrame", padding=(18, 6, 18, 16))
        main.pack(fill="both", expand=True)

        # Panel izquierdo con 2 pestañas claras: ENTRADA y SALIDA
        notebook = ttk.Notebook(main, width=360)
        notebook.pack(side="left", fill="y", padx=(0, 12))

        tab_entrada = ttk.Frame(notebook, style="Card.TFrame", padding=14)
        tab_salida = ttk.Frame(notebook, style="Card.TFrame", padding=14)
        notebook.add(tab_entrada, text="  ENTRADA  ")
        notebook.add(tab_salida, text="  SALIDA  ")

        # --- Pestaña ENTRADA (todos los campos) ---
        self.ent_fields: dict[str, ttk.Entry | ttk.Combobox] = {}
        for lbl, key in [
            ("SKU / Código", "sku"),
            ("Nombre del Producto", "nombre"),
            ("Precio Unitario", "precio"),
            ("Cantidad de Entrada", "cantidad"),
            ("Stock Mínimo", "stock_min"),
            ("Referencia [opcional]", "referencia"),
        ]:
            ttk.Label(tab_entrada, text=lbl, style="Lbl.TLabel").pack(anchor="w", pady=(2, 1))
            e = ttk.Entry(tab_entrada, width=30)
            e.pack(fill="x", pady=(0, 4))
            self.ent_fields[key] = e

        ttk.Label(tab_entrada, text="Categoría", style="Lbl.TLabel").pack(anchor="w", pady=(2, 1))
        cb_c = ttk.Combobox(tab_entrada, state="readonly", width=28)
        cb_c.pack(fill="x", pady=(0, 4))
        self.ent_fields["categoria"] = cb_c

        ttk.Label(tab_entrada, text="Almacén", style="Lbl.TLabel").pack(anchor="w", pady=(2, 1))
        cb_a = ttk.Combobox(tab_entrada, state="readonly", width=28)
        cb_a.pack(fill="x", pady=(0, 8))
        self.ent_fields["almacen"] = cb_a

        b_ent = ttk.Frame(tab_entrada, style="Card.TFrame")
        b_ent.pack(fill="x", pady=(4, 0))
        ttk.Button(b_ent, text="Guardar Entrada", style="Cyan.TButton", command=self._guardar_entrada).grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")
        ttk.Button(b_ent, text="Act. Entrada (SKU/ID)", style="Green.TButton", command=self._actualizar_entrada).grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")
        ttk.Button(b_ent, text="Eliminar Prod.", style="Red.TButton", command=self._delete).grid(row=1, column=0, padx=(0, 4), pady=3, sticky="ew")
        ttk.Button(b_ent, text="Limpiar", style="Gray.TButton", command=self._clear).grid(row=1, column=1, padx=(4, 0), pady=3, sticky="ew")
        b_ent.columnconfigure(0, weight=1)
        b_ent.columnconfigure(1, weight=1)

        # --- Pestaña SALIDA (elegir producto y cuánto sacar) ---
        ttk.Label(tab_salida, text="1. Elige el Producto a Sacar", style="Lbl.TLabel").pack(anchor="w", pady=(4, 2))
        self.cb_salida_prod = ttk.Combobox(tab_salida, state="readonly", width=30)
        self.cb_salida_prod.pack(fill="x", pady=(0, 8))
        self.cb_salida_prod.bind("<<ComboboxSelected>>", lambda _e: self._actualizar_preview_salida())

        self.lbl_stock_disp = ttk.Label(tab_salida, text="Stock disponible: -", style="Info.TLabel")
        self.lbl_stock_disp.pack(anchor="w", pady=(2, 4))

        ttk.Label(tab_salida, text="2. ¿Cuánto vas a sacar? (Cantidad)", style="Lbl.TLabel").pack(anchor="w", pady=(4, 2))
        self.ent_salida_cant = ttk.Entry(tab_salida, width=30)
        self.ent_salida_cant.pack(fill="x", pady=(0, 6))
        self.ent_salida_cant.bind("<KeyRelease>", lambda _e: self._actualizar_preview_salida())

        self.lbl_stock_rest = ttk.Label(tab_salida, text="Stock resultante: -", style="Lbl.TLabel")
        self.lbl_stock_rest.pack(anchor="w", pady=(2, 8))

        ttk.Label(tab_salida, text="Referencia [opcional]", style="Lbl.TLabel").pack(anchor="w", pady=(2, 1))
        self.ent_salida_ref = ttk.Entry(tab_salida, width=30)
        self.ent_salida_ref.pack(fill="x", pady=(0, 12))

        ttk.Button(tab_salida, text="Confirmar Salida", style="Red.TButton", command=self._guardar_salida).pack(fill="x", pady=4)

        # Panel derecho: Buscador y tabla de productos
        right = ttk.Frame(main, style="Card.TFrame", padding=14)
        right.pack(side="right", fill="both", expand=True)

        bar = ttk.Frame(right, style="Card.TFrame")
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Buscar:", style="Lbl.TLabel").pack(side="left", padx=(0, 6))
        self.q_var = tk.StringVar()
        self.q_var.trace_add("write", lambda *_: self._load_products())
        ttk.Entry(bar, textvariable=self.q_var, width=30).pack(side="left")
        ttk.Button(bar, text="Refrescar", style="Gray.TButton", command=self._load_products).pack(side="right")

        cols = ("id", "sku", "nombre", "categoria", "almacen", "precio", "stock", "min")
        self.tree = ttk.Treeview(right, columns=cols, show="headings")
        cfg = {
            "id": ("ID", 45, "center"),
            "sku": ("SKU", 80, "center"),
            "nombre": ("Producto", 230, "w"),
            "categoria": ("Categoría", 130, "w"),
            "almacen": ("Almacén", 130, "w"),
            "precio": ("Precio", 90, "e"),
            "stock": ("Stock", 65, "e"),
            "min": ("Mín.", 55, "e"),
        }
        for c, (t, w, a) in cfg.items():
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor=a)

        sb = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _load_catalogs(self) -> None:
        try:
            with obtener_conexion() as conn:
                cur = conn.cursor()
                cur.execute("SELECT CategoriaId, Nombre FROM dbo.Categorias WHERE Activa = 1 ORDER BY Nombre")
                cats = cur.fetchall()
                self.cat_map = {r.Nombre: r.CategoriaId for r in cats}
                self.ent_fields["categoria"]["values"] = list(self.cat_map.keys())
                if cats:
                    self.ent_fields["categoria"].current(0)

                cur.execute("SELECT AlmacenId, Nombre FROM dbo.Almacenes WHERE Activo = 1 ORDER BY Nombre")
                alms = cur.fetchall()
                self.alm_map = {r.Nombre: r.AlmacenId for r in alms}
                self.ent_fields["almacen"]["values"] = list(self.alm_map.keys())
                if alms:
                    self.ent_fields["almacen"].current(0)
        except Exception as exc:
            messagebox.showerror("Error de conexión", str(exc))

    def _load_products(self) -> None:
        pat = f"%{self.q_var.get().strip()}%"
        try:
            with obtener_conexion() as conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT p.ProductoId, p.SKU, p.Nombre, c.Nombre AS Categoria,
                           a.Nombre AS Almacen, p.PrecioUnitario, p.StockActual, p.StockMinimo
                    FROM dbo.Productos p
                    INNER JOIN dbo.Categorias c ON p.CategoriaId = c.CategoriaId
                    INNER JOIN dbo.Almacenes a  ON p.AlmacenId = a.AlmacenId
                    WHERE p.SKU LIKE ? OR p.Nombre LIKE ? OR c.Nombre LIKE ?
                    ORDER BY p.ProductoId
                """, (pat, pat, pat))
                rows = cur.fetchall()

                cur.execute("SELECT ProductoId, SKU, Nombre, StockActual FROM dbo.Productos WHERE Activo = 1 ORDER BY SKU")
                todos = cur.fetchall()

            self.prod_info = {}
            opciones_salida = []
            for r in todos:
                etiqueta = f"[{r.SKU}] {r.Nombre}"
                opciones_salida.append(etiqueta)
                self.prod_info[etiqueta] = {"id": int(r.ProductoId), "stock": int(r.StockActual)}

            self.cb_salida_prod["values"] = opciones_salida
            if opciones_salida and not self.cb_salida_prod.get():
                self.cb_salida_prod.current(0)
            self._actualizar_preview_salida()

            for item in self.tree.get_children():
                self.tree.delete(item)
            for r in rows:
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        r.ProductoId, r.SKU, r.Nombre, r.Categoria, r.Almacen,
                        f"{float(r.PrecioUnitario):,.2f}", r.StockActual, r.StockMinimo,
                    ),
                )
        except Exception as exc:
            messagebox.showerror("Error al cargar", str(exc))

    def _actualizar_preview_salida(self) -> None:
        etiqueta = self.cb_salida_prod.get()
        info = self.prod_info.get(etiqueta)
        if not info:
            self.lbl_stock_disp.config(text="Stock disponible: -")
            self.lbl_stock_rest.config(text="Stock resultante: -")
            return
        disp = info["stock"]
        self.lbl_stock_disp.config(text=f"Stock disponible: {disp}")
        try:
            cant = int(self.ent_salida_cant.get().strip())
            self.lbl_stock_rest.config(text=f"Stock resultante: {disp - cant}")
        except ValueError:
            self.lbl_stock_rest.config(text=f"Stock resultante: {disp}")

    def _on_select(self, _evt: object) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        v = self.tree.item(sel[0], "values")
        self.selected_id = int(v[0])

        self.ent_fields["sku"].delete(0, "end")
        self.ent_fields["sku"].insert(0, v[1])
        self.ent_fields["nombre"].delete(0, "end")
        self.ent_fields["nombre"].insert(0, v[2])
        self.ent_fields["categoria"].set(v[3])
        self.ent_fields["almacen"].set(v[4])
        self.ent_fields["precio"].delete(0, "end")
        self.ent_fields["precio"].insert(0, str(v[5]).replace(",", ""))
        self.ent_fields["cantidad"].delete(0, "end")
        self.ent_fields["cantidad"].insert(0, "1")
        self.ent_fields["stock_min"].delete(0, "end")
        self.ent_fields["stock_min"].insert(0, str(v[7]))

        etiqueta = f"[{v[1]}] {v[2]}"
        if etiqueta in self.prod_info:
            self.cb_salida_prod.set(etiqueta)
            self._actualizar_preview_salida()

    def _clear(self) -> None:
        self.selected_id = None
        for w in self.ent_fields.values():
            if isinstance(w, ttk.Entry):
                w.delete(0, "end")
            elif isinstance(w, ttk.Combobox) and w["values"]:
                w.current(0)
        self.ent_salida_cant.delete(0, "end")
        self.ent_salida_ref.delete(0, "end")
        self.tree.selection_remove(self.tree.selection())
        self._actualizar_preview_salida()

    def _guardar_entrada(self) -> None:
        try:
            sku = self.ent_fields["sku"].get().strip().upper()
            nombre = self.ent_fields["nombre"].get().strip()
            cat_id = self.cat_map[self.ent_fields["categoria"].get().strip()]
            alm_id = self.alm_map[self.ent_fields["almacen"].get().strip()]
            precio = float(self.ent_fields["precio"].get().strip())
            cantidad = int(self.ent_fields["cantidad"].get().strip())
            smin = int(self.ent_fields["stock_min"].get().strip() or "5")
            ref = self.ent_fields["referencia"].get().strip() or None

            if not sku or not nombre or precio < 0 or cantidad <= 0 or smin < 0:
                messagebox.showwarning("Validación", "Completa todos los campos y asegúrate que la cantidad sea mayor que 0.")
                return

            with obtener_conexion() as conn:
                cur = conn.cursor()
                cur.execute("SELECT ProductoId FROM dbo.Productos WHERE SKU = ?", (sku,))
                row = cur.fetchone()
                if row:
                    prod_id = int(row.ProductoId)
                    cur.execute("""
                        UPDATE dbo.Productos
                        SET Nombre = ?, CategoriaId = ?, AlmacenId = ?, PrecioUnitario = ?,
                            StockMinimo = ?, StockActual = StockActual + ?
                        WHERE ProductoId = ?
                    """, (nombre, cat_id, alm_id, precio, smin, cantidad, prod_id))
                else:
                    cur.execute("""
                        INSERT INTO dbo.Productos (
                            SKU, Nombre, CategoriaId, AlmacenId, PrecioUnitario, StockActual, StockMinimo
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (sku, nombre, cat_id, alm_id, precio, cantidad, smin))
                    cur.execute("SELECT ProductoId FROM dbo.Productos WHERE SKU = ?", (sku,))
                    prod_id = int(cur.fetchone().ProductoId)

                cur.execute("""
                    INSERT INTO dbo.MovimientosInventario (
                        ProductoId, AlmacenId, TipoMovimiento, Cantidad, CostoUnitario, Referencia, Observacion
                    )
                    VALUES (?, ?, 'ENTRADA', ?, ?, ?, ?)
                """, (prod_id, alm_id, cantidad, precio, ref, "Entrada desde Tkinter"))
                conn.commit()

            messagebox.showinfo("Entrada Guardada", f"Entrada de {cantidad} unidades registrada para '{sku}'.")
            self._clear()
            self._load_products()
        except ValueError:
            messagebox.showwarning("Validación", "Precio, cantidad y stock mínimo deben ser numéricos.")
        except pyodbc.IntegrityError as exc:
            if "UQ_Productos_SKU" in str(exc) or "2627" in str(exc):
                entry_sku = self.ent_fields["sku"]
                messagebox.showwarning(
                    "SKU duplicado",
                    "Ese SKU ya existe. Tus demás datos siguen llenos: cambia solo el SKU y pulsa Guardar Entrada.",
                )
                entry_sku.focus_set()
                entry_sku.select_range(0, "end")
            else:
                messagebox.showerror("Error de integridad", str(exc))
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _actualizar_entrada(self) -> None:
        codigo = self.ent_fields["sku"].get().strip().upper()
        if not codigo:
            messagebox.showwarning("Código requerido", "Escribe o selecciona el SKU o ID de la entrada a actualizar.")
            return
        try:
            nueva_cant = int(self.ent_fields["cantidad"].get().strip())
            nuevo_costo = float(self.ent_fields["precio"].get().strip())
            nueva_ref = self.ent_fields["referencia"].get().strip() or None
            if nueva_cant <= 0 or nuevo_costo < 0:
                messagebox.showwarning("Validación", "Cantidad debe ser > 0 y costo >= 0.")
                return

            with obtener_conexion() as conn:
                cur = conn.cursor()
                if codigo.isdigit():
                    cur.execute("""
                        SELECT MovimientoId, ProductoId, Cantidad
                        FROM dbo.MovimientosInventario
                        WHERE MovimientoId = ? AND TipoMovimiento = 'ENTRADA'
                    """, (int(codigo),))
                else:
                    cur.execute("""
                        SELECT TOP 1 m.MovimientoId, m.ProductoId, m.Cantidad
                        FROM dbo.MovimientosInventario m
                        INNER JOIN dbo.Productos p ON m.ProductoId = p.ProductoId
                        WHERE p.SKU = ? AND m.TipoMovimiento = 'ENTRADA'
                        ORDER BY m.MovimientoId DESC
                    """, (codigo,))

                mov = cur.fetchone()
                if not mov:
                    messagebox.showwarning("No encontrado", f"No hay entrada para '{codigo}'.")
                    return

                mov_id = int(mov.MovimientoId)
                prod_id = int(mov.ProductoId)
                diff = nueva_cant - int(mov.Cantidad)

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

            messagebox.showinfo("Entrada Actualizada", f"Entrada #{mov_id} actualizada (ajuste de stock: {diff:+d}).")
            self._load_products()
        except ValueError:
            messagebox.showwarning("Validación", "Cantidad y costo deben ser numéricos.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _guardar_salida(self) -> None:
        etiqueta = self.cb_salida_prod.get()
        info = self.prod_info.get(etiqueta)
        if not info:
            messagebox.showwarning("Selección", "Elige un producto para sacar.")
            return
        try:
            cantidad = int(self.ent_salida_cant.get().strip())
            if cantidad <= 0:
                messagebox.showwarning("Validación", "Indica una cantidad mayor que 0 para sacar.")
                return
            if cantidad > info["stock"]:
                messagebox.showwarning("Stock insuficiente", f"Disponible: {info['stock']} | Solicitado: {cantidad}")
                return

            ref = self.ent_salida_ref.get().strip() or None
            with obtener_conexion() as conn:
                cur = conn.cursor()
                cur.execute("SELECT AlmacenId, PrecioUnitario FROM dbo.Productos WHERE ProductoId = ?", (info["id"],))
                p = cur.fetchone()
                cur.execute(
                    "EXEC dbo.sp_RegistrarMovimiento ?, ?, 'SALIDA', ?, ?, ?, ?",
                    (info["id"], int(p.AlmacenId), cantidad, float(p.PrecioUnitario), ref, "Salida desde Tkinter"),
                )
                conn.commit()

            messagebox.showinfo("Salida Confirmada", f"Se sacaron {cantidad} unidades de {etiqueta}.")
            self.ent_salida_cant.delete(0, "end")
            self.ent_salida_ref.delete(0, "end")
            self._load_products()
        except ValueError:
            messagebox.showwarning("Validación", "La cantidad a sacar debe ser un número entero.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _delete(self) -> None:
        if self.selected_id is None:
            messagebox.showwarning("Aviso", "Selecciona un producto en la tabla.")
            return
        if not messagebox.askyesno("Confirmar", "¿Eliminar producto seleccionado?"):
            return
        try:
            with obtener_conexion() as conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM dbo.Productos WHERE ProductoId = ?", (self.selected_id,))
                conn.commit()
            messagebox.showinfo("Listo", "Producto eliminado.")
            self._clear()
            self._load_products()
        except pyodbc.IntegrityError:
            messagebox.showerror("Error", "El producto tiene movimientos registrados y no puede borrarse.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _on_pdf_1(self) -> None:
        try:
            messagebox.showinfo("PDF Generado", f"Reporte 01 guardado en:\n{exportar_pdf_inventario()}")
        except Exception as exc:
            messagebox.showerror("Error PDF 1", str(exc))

    def _on_pdf_2(self) -> None:
        try:
            messagebox.showinfo("PDF Generado", f"Reporte 02 guardado en:\n{exportar_pdf_movimientos_categorias()}")
        except Exception as exc:
            messagebox.showerror("Error PDF 2", str(exc))


if __name__ == "__main__":
    AppInventarioGUI().mainloop()