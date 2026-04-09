from datetime import date

from utils import round2, parse_iso_date


def get_cobros_map(con, factura_ids):
    if not factura_ids:
        return {}
    placeholders = ','.join('?' for _ in factura_ids)
    rows = con.execute(
        f"SELECT * FROM cobros WHERE factura_id IN ({placeholders}) ORDER BY fecha ASC, id ASC",
        factura_ids
    ).fetchall()
    cobros_map = {fid: [] for fid in factura_ids}
    for row in rows:
        cobros_map[row['factura_id']].append(dict(row))
    return cobros_map


def get_rectificativas_count_map(con, factura_ids):
    if not factura_ids:
        return {}
    placeholders = ','.join('?' for _ in factura_ids)
    rows = con.execute(
        f"SELECT factura_rectificada_id, COUNT(*) as total FROM facturas WHERE factura_rectificada_id IN ({placeholders}) GROUP BY factura_rectificada_id",
        factura_ids
    ).fetchall()
    counts = {fid: 0 for fid in factura_ids}
    for row in rows:
        counts[row['factura_rectificada_id']] = row['total']
    return counts


def enrich_facturas_with_rectification_data(con, facturas):
    facturas_dict = [dict(f) if not isinstance(f, dict) else dict(f) for f in facturas]
    if not facturas_dict:
        return []
    source_ids = [f['factura_rectificada_id'] for f in facturas_dict if f.get('factura_rectificada_id')]
    source_map = {}
    if source_ids:
        placeholders = ','.join('?' for _ in source_ids)
        rows = con.execute(
            f"SELECT id, numero FROM facturas WHERE id IN ({placeholders})",
            source_ids
        ).fetchall()
        source_map = {row['id']: row['numero'] for row in rows}
    counts_map = get_rectificativas_count_map(con, [f['id'] for f in facturas_dict])
    enriched = []
    for factura in facturas_dict:
        factura['factura_rectificada_numero'] = source_map.get(factura.get('factura_rectificada_id'))
        factura['rectificativas_count'] = counts_map.get(factura['id'], 0)
        factura['puede_rectificar'] = factura.get('estado') == 'anulada' and factura['rectificativas_count'] == 0
        enriched.append(factura)
    return enriched


def compute_factura_estado(factura, cobrado_total, today=None):
    today = today or date.today()
    if factura.get('estado') == 'anulada':
        return 'anulada'
    total = round2(factura.get('total', 0))
    cobrado_total = round2(cobrado_total)
    pendiente = round2(max(0, total - cobrado_total))
    fecha_vencimiento = parse_iso_date(factura.get('fecha_vencimiento'))
    if pendiente <= 0.009:
        return 'cobrada'
    if cobrado_total > 0:
        return 'parcial'
    if fecha_vencimiento and fecha_vencimiento < today:
        return 'vencida'
    return 'emitida'


def enrich_facturas_with_payment_data(con, facturas, include_cobros=False, today=None):
    today = today or date.today()
    facturas_dict = [dict(f) if not isinstance(f, dict) else dict(f) for f in facturas]
    if not facturas_dict:
        return []
    cobros_map = get_cobros_map(con, [f['id'] for f in facturas_dict])
    enriched = []
    for factura in facturas_dict:
        cobros = cobros_map.get(factura['id'], [])
        cobrado = round2(sum(c['importe'] for c in cobros))
        pendiente = round2(max(0, factura['total'] - cobrado))
        factura['cobrado_total'] = cobrado
        factura['pendiente_total'] = pendiente
        factura['cobros_count'] = len(cobros)
        factura['estado_real'] = compute_factura_estado(factura, cobrado, today=today)
        factura['esta_vencida'] = factura['estado_real'] == 'vencida'
        if include_cobros:
            factura['cobros'] = cobros
        enriched.append(factura)
    return enriched


def refresh_factura_payment_status(con, factura_id):
    factura = con.execute("SELECT id, total, estado FROM facturas WHERE id=?", (factura_id,)).fetchone()
    if not factura or factura['estado'] == 'anulada':
        return
    cobros = con.execute("SELECT fecha, importe FROM cobros WHERE factura_id=? ORDER BY fecha DESC, id DESC", (factura_id,)).fetchall()
    cobrado = round2(sum(c['importe'] for c in cobros))
    if cobrado >= round2(factura['total']) - 0.009:
        fecha_cobro = cobros[0]['fecha'] if cobros else None
        con.execute("UPDATE facturas SET estado='cobrada', fecha_cobro=? WHERE id=?", (fecha_cobro, factura_id))
    else:
        con.execute("UPDATE facturas SET estado='emitida', fecha_cobro=NULL WHERE id=?", (factura_id,))
