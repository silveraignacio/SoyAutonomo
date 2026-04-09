from utils import round2, to_float


def default_invoice_line(config=None):
    return {
        'descripcion': '',
        'cantidad': 1,
        'precio_unitario': '',
        'base_imponible': 0,
        'tipo_iva': 21,
        'cuota_iva': 0,
        'total': 0,
    }


def extract_invoice_line_drafts(form, tipo_op='nacional', config=None, clasificacion=None):
    descs = form.getlist('linea_descripcion')
    cantidades = form.getlist('linea_cantidad')
    precios = form.getlist('linea_precio_unitario')
    ivas = form.getlist('linea_tipo_iva')
    max_len = max(len(descs), len(cantidades), len(precios), len(ivas), 0)
    drafts = []
    iva_applies = tipo_op == 'nacional' or clasificacion == 'servicio_ue_b2c'
    for idx in range(max_len):
        draft = {
            **default_invoice_line(config),
            'descripcion': (descs[idx] if idx < len(descs) else '').strip(),
            'cantidad': cantidades[idx] if idx < len(cantidades) else '1',
            'precio_unitario': precios[idx] if idx < len(precios) else '',
            'tipo_iva': (ivas[idx] if idx < len(ivas) else '21') if iva_applies else '0',
        }
        if any(str(v).strip() for v in draft.values()):
            drafts.append(draft)
    return drafts or [default_invoice_line(config)]


def parse_invoice_lines(form, tipo_op='nacional', config=None, allow_negative=False, clasificacion=None):
    drafts = extract_invoice_line_drafts(form, tipo_op=tipo_op, config=config, clasificacion=clasificacion)
    lineas = []
    iva_applies = tipo_op == 'nacional' or clasificacion == 'servicio_ue_b2c'
    for idx, draft in enumerate(drafts, 1):
        descripcion = draft['descripcion'].strip()
        cantidad = to_float(draft['cantidad'], 0)
        precio_unitario = to_float(draft['precio_unitario'], 0)
        tipo_iva = to_float(draft['tipo_iva'], 0) if iva_applies else 0
        if not descripcion:
            raise ValueError(f'La linea {idx} necesita una descripcion.')
        if cantidad <= 0:
            raise ValueError(f'La cantidad de la linea {idx} debe ser mayor que cero.')
        if not allow_negative and precio_unitario < 0:
            raise ValueError(f'El precio unitario de la linea {idx} no puede ser negativo.')
        base = round2(cantidad * precio_unitario)
        cuota_iva = round2(base * tipo_iva / 100)
        total = round2(base + cuota_iva)
        lineas.append({
            'orden': idx,
            'descripcion': descripcion,
            'cantidad': cantidad,
            'precio_unitario': precio_unitario,
            'base_imponible': base,
            'tipo_iva': tipo_iva,
            'cuota_iva': cuota_iva,
            'total': total,
        })
    if not lineas:
        raise ValueError('Anade al menos una linea a la factura.')
    return lineas


def summarize_invoice_concept(lineas):
    partes = [linea['descripcion'].strip() for linea in lineas if linea.get('descripcion')]
    if not partes:
        return ''
    resumen = ' / '.join(partes[:3])
    if len(partes) > 3:
        resumen += ' / ...'
    return resumen[:240]


def single_rate(lineas, key):
    rates = sorted({round2(linea.get(key, 0)) for linea in lineas})
    return rates[0] if len(rates) == 1 else 0


def rate_summary(lineas, key):
    rates = []
    for linea in lineas:
        rate = round2(linea.get(key, 0))
        if rate not in rates:
            rates.append(rate)
    if not rates or rates == [0]:
        return '—'
    labels = []
    for rate in rates:
        if float(rate).is_integer():
            labels.append(f"{int(rate)}%")
        else:
            labels.append(f"{rate:.2f}%")
    return ' / '.join(labels)


def totals_from_invoice_lines(lineas, tipo_op='nacional', tipo_irpf=0):
    base_imponible = round2(sum(linea['base_imponible'] for linea in lineas))
    cuota_iva = round2(sum(linea['cuota_iva'] for linea in lineas))
    cuota_irpf = round2(base_imponible * to_float(tipo_irpf, 0) / 100)
    return {
        'concepto': summarize_invoice_concept(lineas),
        'base_imponible': base_imponible,
        'tipo_iva': single_rate(lineas, 'tipo_iva') if tipo_op == 'nacional' else 0,
        'cuota_iva': cuota_iva,
        'tipo_irpf': to_float(tipo_irpf, 0),
        'cuota_irpf': cuota_irpf,
        'total': round2(base_imponible + cuota_iva - cuota_irpf),
        'iva_resumen': rate_summary(lineas, 'tipo_iva') if tipo_op == 'nacional' else '—',
        'irpf_resumen': (
            f"{int(to_float(tipo_irpf, 0))}%" if to_float(tipo_irpf, 0) > 0 and float(to_float(tipo_irpf, 0)).is_integer()
            else (f"{to_float(tipo_irpf, 0):.2f}%" if to_float(tipo_irpf, 0) > 0 else '—')
        ),
    }


def build_legacy_invoice_line(factura):
    if not factura:
        return None
    base = round2(factura['base_imponible'])
    return {
        'orden': 1,
        'descripcion': factura['concepto'],
        'cantidad': 1.0,
        'precio_unitario': base,
        'base_imponible': base,
        'tipo_iva': round2(factura['tipo_iva']),
        'cuota_iva': round2(factura['cuota_iva']),
        'total': round2(base + factura['cuota_iva']),
    }


def get_factura_lineas(con, factura_id, factura=None):
    rows = con.execute(
        "SELECT * FROM factura_lineas WHERE factura_id=? ORDER BY orden ASC, id ASC",
        (factura_id,)
    ).fetchall()
    if rows:
        return [dict(r) for r in rows]
    legacy = build_legacy_invoice_line(factura)
    return [legacy] if legacy else []


def get_factura_lineas_map(con, facturas):
    facturas_dict = [dict(f) if not isinstance(f, dict) else f for f in facturas]
    if not facturas_dict:
        return {}
    ids = [factura['id'] for factura in facturas_dict]
    placeholders = ','.join('?' for _ in ids)
    rows = con.execute(
        f"SELECT * FROM factura_lineas WHERE factura_id IN ({placeholders}) ORDER BY factura_id ASC, orden ASC, id ASC",
        ids
    ).fetchall()
    lineas_map = {factura['id']: [] for factura in facturas_dict}
    for row in rows:
        lineas_map[row['factura_id']].append(dict(row))
    for factura in facturas_dict:
        if not lineas_map[factura['id']]:
            legacy = build_legacy_invoice_line(factura)
            if legacy:
                lineas_map[factura['id']] = [legacy]
    return lineas_map


def save_factura_lineas(con, factura_id, lineas):
    con.execute("DELETE FROM factura_lineas WHERE factura_id=?", (factura_id,))
    for linea in lineas:
        con.execute("""
            INSERT INTO factura_lineas
            (factura_id, orden, descripcion, cantidad, precio_unitario, base_imponible,
             tipo_iva, cuota_iva, tipo_irpf, cuota_irpf, total)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            factura_id, linea['orden'], linea['descripcion'], linea['cantidad'],
            linea['precio_unitario'], linea['base_imponible'], linea['tipo_iva'],
            linea['cuota_iva'], 0, 0, linea['total']
        ))
