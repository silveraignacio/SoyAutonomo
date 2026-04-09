from datetime import date, timedelta

from extensions import get_db


def _auto_vencimiento(fecha_str, config):
    """Calcula fecha_vencimiento sumando vencimiento_dias a la fecha de la factura."""
    try:
        dias = int(config.get('vencimiento_dias') or 0)
        if dias <= 0:
            return None
        base = date.fromisoformat(fecha_str)
        return (base + timedelta(days=dias)).isoformat()
    except Exception:
        return None


def next_invoice_number(serie='F'):
    con = get_db()
    year = date.today().year
    row = con.execute(
        "SELECT numero FROM facturas WHERE serie=? AND numero LIKE ? ORDER BY numero DESC LIMIT 1",
        (serie, f'{serie}{year}%')
    ).fetchone()
    con.close()
    if row:
        try:
            n = int(row['numero'].replace(serie, '').replace(str(year), '').lstrip('-/'))
            return f"{serie}{year}-{n+1:04d}"
        except Exception:
            pass
    return f"{serie}{year}-0001"


def next_recepcion_number(year=None):
    year = year or date.today().year
    con = get_db()
    row = con.execute(
        "SELECT numero_recepcion FROM gastos WHERE numero_recepcion LIKE ? ORDER BY numero_recepcion DESC LIMIT 1",
        (f"R{year}-%",)
    ).fetchone()
    con.close()
    if row:
        try:
            seq = int(row['numero_recepcion'].split('-')[-1]) + 1
            return f"R{year}-{seq:04d}"
        except Exception:
            pass
    return f"R{year}-0001"


def next_presupuesto_number():
    year = date.today().year
    con = get_db()
    row = con.execute(
        "SELECT numero FROM presupuestos WHERE numero LIKE ? ORDER BY numero DESC LIMIT 1",
        (f"P{year}-%",)
    ).fetchone()
    con.close()
    if row:
        try:
            seq = int(row['numero'].split('-')[-1]) + 1
            return f"P{year}-{seq:04d}"
        except Exception:
            pass
    return f"P{year}-0001"


def get_presupuesto_lineas(con, presupuesto_id):
    return [dict(r) for r in con.execute(
        "SELECT * FROM presupuesto_lineas WHERE presupuesto_id=? ORDER BY orden ASC, id ASC",
        (presupuesto_id,)
    ).fetchall()]


def save_presupuesto_lineas(con, presupuesto_id, lineas):
    con.execute("DELETE FROM presupuesto_lineas WHERE presupuesto_id=?", (presupuesto_id,))
    for linea in lineas:
        con.execute("""
            INSERT INTO presupuesto_lineas
            (presupuesto_id, orden, descripcion, cantidad, precio_unitario,
             base_imponible, tipo_iva, cuota_iva, total)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            presupuesto_id, linea['orden'], linea['descripcion'], linea['cantidad'],
            linea['precio_unitario'], linea['base_imponible'], linea['tipo_iva'],
            linea['cuota_iva'], linea['total']
        ))
