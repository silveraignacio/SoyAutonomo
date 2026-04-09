import sqlite3
import json
from datetime import date

from config import DB


def get_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def cfg():
    con = get_db()
    rows = con.execute("SELECT key, value FROM config").fetchall()
    con.close()
    return {r['key']: r['value'] for r in rows}


def _epigrafes_list(value):
    """Convierte el valor guardado de epigrafe_iae (JSON o string) a lista."""
    if not value:
        return ['']
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return parsed if parsed else ['']
        return [str(parsed)]
    except (ValueError, TypeError):
        return [value]


def init_db():
    con = get_db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS config (
        key TEXT PRIMARY KEY,
        value TEXT
    );

    CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        nif TEXT,
        direccion TEXT,
        ciudad TEXT,
        cp TEXT,
        pais TEXT DEFAULT 'España',
        email TEXT,
        tipo TEXT DEFAULT 'nacional',
        persona_tipo TEXT DEFAULT 'empresa',
        nif_iva TEXT,
        vies_validado INTEGER DEFAULT 0,
        vies_fecha DATE,
        notas TEXT
    );

    CREATE TABLE IF NOT EXISTS facturas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero TEXT NOT NULL UNIQUE,
        serie TEXT DEFAULT 'F',
        fecha DATE NOT NULL,
        fecha_vencimiento DATE,
        fecha_operacion DATE,
        cliente_id INTEGER REFERENCES clientes(id),
        factura_rectificada_id INTEGER REFERENCES facturas(id),
        motivo_rectificacion TEXT,
        tipo_rectificativa TEXT,
        metodo_rectificacion TEXT DEFAULT 'sustitucion',
        concepto TEXT NOT NULL,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 21,
        cuota_iva REAL NOT NULL DEFAULT 0,
        tipo_irpf REAL NOT NULL DEFAULT 0,
        cuota_irpf REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0,
        tipo_operacion TEXT DEFAULT 'nacional',
        clasificacion_fiscal TEXT DEFAULT 'sujeta_no_exenta',
        estado TEXT DEFAULT 'emitida',
        fecha_cobro DATE,
        notas TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS factura_lineas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        factura_id INTEGER NOT NULL REFERENCES facturas(id) ON DELETE CASCADE,
        orden INTEGER NOT NULL DEFAULT 1,
        descripcion TEXT NOT NULL,
        cantidad REAL NOT NULL DEFAULT 1,
        precio_unitario REAL NOT NULL DEFAULT 0,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 0,
        cuota_iva REAL NOT NULL DEFAULT 0,
        tipo_irpf REAL NOT NULL DEFAULT 0,
        cuota_irpf REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS proveedores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        nif TEXT,
        direccion TEXT,
        ciudad TEXT,
        cp TEXT,
        pais TEXT DEFAULT 'España',
        email TEXT,
        tipo TEXT DEFAULT 'nacional',
        nif_iva TEXT,
        vies_validado INTEGER DEFAULT 0,
        vies_fecha DATE,
        notas TEXT
    );

    CREATE TABLE IF NOT EXISTS gastos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero_factura TEXT,
        numero_recepcion TEXT,
        proveedor_id INTEGER REFERENCES proveedores(id),
        fecha DATE NOT NULL,
        proveedor TEXT NOT NULL,
        nif_proveedor TEXT,
        concepto TEXT NOT NULL,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 21,
        cuota_iva REAL NOT NULL DEFAULT 0,
        cuota_iva_deducible REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0,
        categoria TEXT DEFAULT 'otros',
        origen_fiscal TEXT DEFAULT 'interior',
        tratamiento_iva TEXT DEFAULT 'interior_deducible',
        deducible_irpf_pct REAL NOT NULL DEFAULT 100,
        es_bien_inversion INTEGER DEFAULT 0,
        estado TEXT DEFAULT 'pendiente',
        fecha_pago DATE,
        notas TEXT,
        adjunto_path TEXT,
        adjunto_nombre TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cobros (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        factura_id INTEGER NOT NULL REFERENCES facturas(id) ON DELETE CASCADE,
        fecha DATE NOT NULL,
        importe REAL NOT NULL DEFAULT 0,
        metodo TEXT DEFAULT 'transferencia',
        referencia TEXT,
        notas TEXT,
        comprobante_path TEXT,
        comprobante_nombre TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS pagos_fraccionados_irpf (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        trimestre INTEGER NOT NULL,
        importe REAL NOT NULL DEFAULT 0,
        notas TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(year, trimestre)
    );

    CREATE TABLE IF NOT EXISTS ajustes_modelo_130 (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        trimestre INTEGER NOT NULL,
        minoracion_c13 REAL NOT NULL DEFAULT 0,
        negativos_previos_c15 REAL NOT NULL DEFAULT 0,
        deduccion_vivienda_c16 REAL NOT NULL DEFAULT 0,
        complementaria_c18 REAL NOT NULL DEFAULT 0,
        notas TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(year, trimestre)
    );

    CREATE TABLE IF NOT EXISTS pagos_reta (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        mes INTEGER NOT NULL,
        importe REAL NOT NULL DEFAULT 0,
        fecha_pago DATE,
        es_tarifa_plana INTEGER DEFAULT 0,
        notas TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(year, mes)
    );

    CREATE TABLE IF NOT EXISTS presupuestos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero TEXT NOT NULL UNIQUE,
        fecha DATE NOT NULL,
        fecha_validez DATE,
        cliente_id INTEGER REFERENCES clientes(id),
        concepto TEXT NOT NULL,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 21,
        cuota_iva REAL NOT NULL DEFAULT 0,
        tipo_irpf REAL NOT NULL DEFAULT 0,
        cuota_irpf REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0,
        tipo_operacion TEXT DEFAULT 'nacional',
        condiciones TEXT,
        notas TEXT,
        estado TEXT DEFAULT 'borrador',
        factura_id INTEGER REFERENCES facturas(id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS presupuesto_lineas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        presupuesto_id INTEGER NOT NULL REFERENCES presupuestos(id) ON DELETE CASCADE,
        orden INTEGER NOT NULL DEFAULT 1,
        descripcion TEXT NOT NULL,
        cantidad REAL NOT NULL DEFAULT 1,
        precio_unitario REAL NOT NULL DEFAULT 0,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 0,
        cuota_iva REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS obligaciones_fiscales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL,
        periodo TEXT NOT NULL,
        modelo TEXT NOT NULL,
        fecha_vencimiento DATE NOT NULL,
        fecha_presentacion DATE,
        estado TEXT DEFAULT 'pendiente',
        importe REAL,
        notas TEXT,
        UNIQUE(year, periodo, modelo)
    );

    CREATE TABLE IF NOT EXISTS amortizaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        descripcion TEXT NOT NULL,
        categoria TEXT DEFAULT 'otros',
        fecha_compra DATE NOT NULL,
        valor_compra REAL NOT NULL,
        vida_util_anos INTEGER NOT NULL DEFAULT 5,
        cuota_anual_override REAL,
        notas TEXT,
        adjunto_path TEXT,
        adjunto_nombre TEXT
    );

    CREATE TABLE IF NOT EXISTS plantillas_gasto (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proveedor_id INTEGER REFERENCES proveedores(id),
        proveedor TEXT NOT NULL,
        nif_proveedor TEXT,
        concepto TEXT NOT NULL,
        base_imponible REAL NOT NULL DEFAULT 0,
        tipo_iva REAL NOT NULL DEFAULT 21,
        categoria TEXT DEFAULT 'otros',
        origen_fiscal TEXT DEFAULT 'interior',
        tratamiento_iva TEXT DEFAULT 'interior_deducible',
        deducible_irpf_pct REAL NOT NULL DEFAULT 100,
        periodicidad TEXT DEFAULT 'mensual',
        activa INTEGER DEFAULT 1,
        notas TEXT
    );

    """)
    cols_clientes = {r['name'] for r in con.execute("PRAGMA table_info(clientes)").fetchall()}
    cols_facturas = {r['name'] for r in con.execute("PRAGMA table_info(facturas)").fetchall()}
    cols_gastos   = {r['name'] for r in con.execute("PRAGMA table_info(gastos)").fetchall()}
    cols_cobros   = {r['name'] for r in con.execute("PRAGMA table_info(cobros)").fetchall()}
    if 'vies_validado' not in cols_clientes:
        con.execute("ALTER TABLE clientes ADD COLUMN vies_validado INTEGER DEFAULT 0")
    if 'vies_fecha' not in cols_clientes:
        con.execute("ALTER TABLE clientes ADD COLUMN vies_fecha DATE")
    if 'fecha_vencimiento' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN fecha_vencimiento DATE")
    if 'factura_rectificada_id' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN factura_rectificada_id INTEGER REFERENCES facturas(id)")
    if 'motivo_rectificacion' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN motivo_rectificacion TEXT")
    if 'tipo_rectificativa' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN tipo_rectificativa TEXT")
    if 'metodo_rectificacion' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN metodo_rectificacion TEXT DEFAULT 'sustitucion'")
    if 'clasificacion_fiscal' not in cols_facturas:
        con.execute("ALTER TABLE facturas ADD COLUMN clasificacion_fiscal TEXT DEFAULT 'sujeta_no_exenta'")
        con.execute("""
            UPDATE facturas
            SET clasificacion_fiscal = CASE
                WHEN tipo_operacion='ue' THEN 'servicio_ue_b2b'
                WHEN tipo_operacion='extraue' THEN 'servicio_fuera_tai'
                ELSE 'sujeta_no_exenta'
            END
            WHERE clasificacion_fiscal IS NULL OR clasificacion_fiscal=''
        """)
    if 'origen_fiscal' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN origen_fiscal TEXT DEFAULT 'interior'")
        con.execute("""
            UPDATE gastos
            SET origen_fiscal = CASE
                WHEN categoria='intracomunitario' THEN 'ue'
                WHEN categoria IN ('ss','seguro','financieros') THEN 'sin_iva'
                ELSE 'interior'
            END
            WHERE origen_fiscal IS NULL OR origen_fiscal=''
        """)
    if 'tratamiento_iva' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN tratamiento_iva TEXT DEFAULT 'interior_deducible'")
        con.execute("""
            UPDATE gastos
            SET tratamiento_iva = CASE
                WHEN categoria='intracomunitario' THEN 'intracom_autorepercusion'
                WHEN categoria IN ('ss','seguro','financieros') THEN 'sin_iva_exento'
                ELSE 'interior_deducible'
            END
            WHERE tratamiento_iva IS NULL OR tratamiento_iva=''
        """)
    if 'comprobante_path' not in cols_cobros:
        con.execute("ALTER TABLE cobros ADD COLUMN comprobante_path TEXT")
    if 'comprobante_nombre' not in cols_cobros:
        con.execute("ALTER TABLE cobros ADD COLUMN comprobante_nombre TEXT")
    cols_pagos_reta = {r['name'] for r in con.execute("PRAGMA table_info(pagos_reta)").fetchall()}
    if 'comprobante_path' not in cols_pagos_reta:
        con.execute("ALTER TABLE pagos_reta ADD COLUMN comprobante_path TEXT")
    if 'comprobante_nombre' not in cols_pagos_reta:
        con.execute("ALTER TABLE pagos_reta ADD COLUMN comprobante_nombre TEXT")
    if 'proveedor_id' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN proveedor_id INTEGER REFERENCES proveedores(id)")
    if 'numero_recepcion' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN numero_recepcion TEXT")
        existing = con.execute("SELECT id, fecha FROM gastos ORDER BY fecha, id").fetchall()
        year_seq = {}
        for row in existing:
            y = row['fecha'][:4] if row['fecha'] else str(date.today().year)
            year_seq[y] = year_seq.get(y, 0) + 1
            con.execute("UPDATE gastos SET numero_recepcion=? WHERE id=?",
                        (f"R{y}-{year_seq[y]:04d}", row['id']))
    if 'adjunto_path' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN adjunto_path TEXT")
    if 'adjunto_nombre' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN adjunto_nombre TEXT")
    if 'plantilla_id' not in cols_gastos:
        con.execute("ALTER TABLE gastos ADD COLUMN plantilla_id INTEGER REFERENCES plantillas_gasto(id)")
    cols_clientes = {r['name'] for r in con.execute("PRAGMA table_info(clientes)").fetchall()}
    if 'persona_tipo' not in cols_clientes:
        con.execute("ALTER TABLE clientes ADD COLUMN persona_tipo TEXT DEFAULT 'empresa'")
    cols_amort = {r['name'] for r in con.execute("PRAGMA table_info(amortizaciones)").fetchall()}
    if 'adjunto_path' not in cols_amort:
        con.execute("ALTER TABLE amortizaciones ADD COLUMN adjunto_path TEXT")
    if 'adjunto_nombre' not in cols_amort:
        con.execute("ALTER TABLE amortizaciones ADD COLUMN adjunto_nombre TEXT")
    defaults = {
        'nombre': 'Mi Empresa',
        'nif': '',
        'direccion': '',
        'ciudad': '',
        'cp': '',
        'pais': 'España',
        'email': '',
        'telefono': '',
        'iban': '',
        'logo_path': '',
        'irpf_tipo': '15',
        'nuevo_autonomo': '0',
        'setup_skipped': '0',
        'regimen_irpf': 'directa_simplificada',
        'criterio_iva': 'devengo_general',
        'fecha_alta_reta': '',
        'reta_tarifa_plana': '0',
        'fecha_inicio_actividad': '',
        'serie_defecto': 'F',
        'vencimiento_dias': '30',
        'pie_factura': '',
        'epigrafe_iae': '',
        'nif_iva_propio': '',
    }
    for k, v in defaults.items():
        con.execute("INSERT OR IGNORE INTO config (key,value) VALUES (?,?)", (k, v))
    con.commit()
    con.close()
