from extensions import get_db, cfg
from utils import round2, to_float, clean_text, trimestre_bounds, supported_iva_bucket, fiscal_issue
from constants import CATEGORIAS, GASTO_TRATAMIENTOS
from services.invoice_lines import get_factura_lineas_map
from services.invoice_fiscal import invoice_classification_options, default_invoice_classification
from services.expense_fiscal import default_gasto_origen, default_gasto_tratamiento
from services.amortization import total_amortizaciones_anno


def load_facturas_period(con, start_date, end_date):
    rows = con.execute(
        "SELECT f.*, c.nombre as cliente_nombre, c.nif as cliente_nif "
        "FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id "
        "WHERE f.fecha BETWEEN ? AND ? AND f.estado!='anulada'",
        (start_date, end_date),
    ).fetchall()
    return [dict(row) for row in rows]


def load_gastos_period(con, start_date, end_date):
    rows = con.execute(
        "SELECT * FROM gastos WHERE fecha BETWEEN ? AND ?",
        (start_date, end_date),
    ).fetchall()
    return [dict(row) for row in rows]


def collect_fiscal_issues(facturas, lineas_map, gastos):
    issues = []
    categoria_keys = {key for key, _label in CATEGORIAS}
    for factura in facturas:
        lineas = lineas_map.get(factura['id'], [])
        clasificacion = factura.get('clasificacion_fiscal') or default_invoice_classification(factura['tipo_operacion'])
        allowed = {value for value, _label in invoice_classification_options(factura['tipo_operacion'])}
        if not lineas:
            issues.append(fiscal_issue(
                'warning',
                f"Factura {factura['numero']} sin líneas",
                'La factura no tiene líneas detalladas y puede requerir revisión manual para cuadrar IVA e IRPF.',
                blocks_303=True, blocks_130=True, blocks_390=True, blocks_irpf=True,
            ))
            continue
        if clasificacion not in allowed:
            issues.append(fiscal_issue(
                'danger',
                f"Clasificación fiscal inválida en {factura['numero']}",
                'La clasificación fiscal no es coherente con el tipo de operación elegido.',
                blocks_303=True, blocks_390=True,
            ))
            continue
        if factura['tipo_operacion'] == 'nacional':
            has_iva = any(abs(linea['tipo_iva']) > 0.009 or abs(linea['cuota_iva']) > 0.009 for linea in lineas)
            if clasificacion == 'sujeta_no_exenta' and not has_iva:
                issues.append(fiscal_issue(
                    'warning',
                    f"Factura {factura['numero']} sin IVA interior",
                    'Una operación nacional sujeta y no exenta debería llevar cuota de IVA en las líneas.',
                    blocks_303=True, blocks_390=True,
                ))
            if clasificacion in {'exenta', 'no_sujeta'} and has_iva:
                issues.append(fiscal_issue(
                    'danger',
                    f"Factura {factura['numero']} con IVA incompatible",
                    'Las operaciones nacionales exentas o no sujetas deben ir sin IVA interior.',
                    blocks_303=True, blocks_390=True,
                ))
            for linea in lineas:
                if supported_iva_bucket(linea['tipo_iva']) is None and abs(linea['base_imponible']) > 0.009:
                    issues.append(fiscal_issue(
                        'warning',
                        f"Tipo de IVA no soportado en {factura['numero']}",
                        f"La línea \"{linea['descripcion']}\" usa {linea['tipo_iva']}% y la app solo reparte automáticamente 4%, 10% y 21% en el 303/390.",
                        blocks_303=True, blocks_390=True,
                    ))
        elif clasificacion == 'servicio_ue_b2c':
            has_iva = any(abs(linea['cuota_iva']) > 0.009 for linea in lineas)
            if not has_iva:
                issues.append(fiscal_issue(
                    'warning',
                    f"Factura B2C UE {factura['numero']} sin IVA",
                    'Los servicios B2C intracomunitarios deben llevar IVA español.',
                    blocks_303=True, blocks_390=True,
                ))
        else:
            for linea in lineas:
                if abs(linea['cuota_iva']) > 0.009:
                    issues.append(fiscal_issue(
                        'danger',
                        f"IVA incoherente en {factura['numero']}",
                        'Una factura UE o extra-UE no debería llevar cuota de IVA interior en este flujo.',
                        blocks_303=True, blocks_390=True,
                    ))
                    break
        if factura['tipo_operacion'] == 'ue' and clasificacion == 'otra_ue':
            issues.append(fiscal_issue(
                'warning',
                f"Factura UE {factura['numero']} sin clasificación AEAT cerrada",
                'La operación UE está marcada como "otra" y la app no la ubicará automáticamente en casillas informativas.',
                blocks_303=True, blocks_390=True,
            ))
        if factura['tipo_operacion'] == 'extraue' and clasificacion == 'otra_extraue':
            issues.append(fiscal_issue(
                'warning',
                f"Factura extra-UE {factura['numero']} sin clasificación AEAT cerrada",
                'La operación extra-UE está marcada como "otra" y la app no la ubicará automáticamente en casillas informativas.',
                blocks_303=True, blocks_390=True,
            ))
        if factura['tipo_operacion'] == 'ue' and not clean_text(factura.get('cliente_nif')):
            issues.append(fiscal_issue(
                'warning',
                f"Factura UE {factura['numero']} sin NIF del cliente",
                'Conviene revisar la identificación fiscal del destinatario antes de usarla en modelos y libros.',
                blocks_303=False, blocks_390=False,
            ))

    for gasto in gastos:
        origen = gasto.get('origen_fiscal') or default_gasto_origen(gasto['categoria'])
        tratamiento = gasto.get('tratamiento_iva') or default_gasto_tratamiento(gasto['categoria'], origen)
        allowed_tratamientos = {
            value for value, _label, origins in GASTO_TRATAMIENTOS
            if origen in origins
        }
        if gasto['categoria'] not in categoria_keys:
            issues.append(fiscal_issue(
                'warning',
                f"Gasto {gasto['numero_factura'] or gasto['id']} con categoría no soportada",
                'La categoría del gasto no está reconocida por la app y puede requerir revisión manual.',
                blocks_303=True, blocks_130=True, blocks_390=True, blocks_irpf=True,
            ))
        if tratamiento not in allowed_tratamientos:
            issues.append(fiscal_issue(
                'danger',
                f"Gasto {gasto['numero_factura'] or gasto['id']} con tratamiento de IVA incoherente",
                'El origen fiscal y el tratamiento de IVA del gasto no son compatibles.',
                blocks_303=True, blocks_390=True,
            ))
        if round2(gasto['cuota_iva_deducible']) - round2(gasto['cuota_iva']) > 0.009:
            issues.append(fiscal_issue(
                'danger',
                f"Gasto {gasto['numero_factura'] or gasto['id']} con IVA deducible superior al soportado",
                'Revisa la base, el tipo de IVA o el porcentaje deducible del gasto.',
                blocks_303=True, blocks_390=True,
            ))
        if origen == 'ue' and tratamiento == 'intracom_autorepercusion' and abs(gasto['base_imponible']) > 0.009 and abs(gasto['cuota_iva']) <= 0.009:
            issues.append(fiscal_issue(
                'warning',
                f"Gasto UE {gasto['numero_factura'] or gasto['id']} sin cuota autorepercutida",
                'La compra intracomunitaria debería registrar la cuota para reflejarse bien en el 303 y el 390.',
                blocks_303=True, blocks_390=True,
            ))
        if origen == 'ue' and tratamiento == 'intracom_autorepercusion' and not clean_text(gasto.get('nif_proveedor')):
            issues.append(fiscal_issue(
                'warning',
                f"Gasto UE {gasto['numero_factura'] or gasto['id']} sin NIF-IVA del proveedor",
                'Conviene guardar el NIF-IVA del proveedor comunitario para sostener la clasificación fiscal.',
                blocks_303=True, blocks_390=True,
            ))
        if abs(gasto['cuota_iva_deducible']) > 0.009 and not clean_text(gasto.get('nif_proveedor')):
            issues.append(fiscal_issue(
                'warning',
                f"Gasto {gasto['numero_factura'] or gasto['id']} sin NIF del proveedor",
                'No bloquea el cálculo, pero conviene completarlo para tener soporte documental más sólido.',
            ))
    return issues


def calculate_303_summary(facturas, lineas_map, gastos):
    iva_dev = {tipo: {'base': 0.0, 'cuota': 0.0} for tipo in (21.0, 10.0, 4.0)}
    iva_dev_otros = {'base': 0.0, 'cuota': 0.0}
    for factura in facturas:
        clasificacion = factura.get('clasificacion_fiscal') or default_invoice_classification(factura['tipo_operacion'])
        if not (
            (factura['tipo_operacion'] == 'nacional' and clasificacion == 'sujeta_no_exenta')
            or (factura['tipo_operacion'] == 'ue' and clasificacion == 'servicio_ue_b2c')
        ):
            continue
        for linea in lineas_map.get(factura['id'], []):
            bucket = supported_iva_bucket(linea['tipo_iva'])
            target = iva_dev[bucket] if bucket is not None else iva_dev_otros
            target['base'] += linea['base_imponible']
            target['cuota'] += linea['cuota_iva']

    iva_intra_compras = {'base': 0.0, 'cuota': 0.0}
    for gasto in gastos:
        origen = gasto.get('origen_fiscal') or default_gasto_origen(gasto['categoria'])
        tratamiento = gasto.get('tratamiento_iva') or default_gasto_tratamiento(gasto['categoria'], origen)
        if origen == 'ue' and tratamiento == 'intracom_autorepercusion':
            iva_intra_compras['base'] += gasto['base_imponible']
            iva_intra_compras['cuota'] += gasto['cuota_iva']

    iva_dev = {
        int(tipo): {'base': round2(values['base']), 'cuota': round2(values['cuota'])}
        for tipo, values in iva_dev.items()
    }
    iva_dev_otros = {'base': round2(iva_dev_otros['base']), 'cuota': round2(iva_dev_otros['cuota'])}
    iva_intra_compras = {'base': round2(iva_intra_compras['base']), 'cuota': round2(iva_intra_compras['cuota'])}

    total_iva_devengado = round2(sum(v['cuota'] for v in iva_dev.values()) + iva_dev_otros['cuota'] + iva_intra_compras['cuota'])
    iva_soportado = round2(sum(
        g['cuota_iva_deducible'] for g in gastos
        if (g.get('tratamiento_iva') or default_gasto_tratamiento(g['categoria'], g.get('origen_fiscal'))) in {'interior_deducible', 'intracom_autorepercusion', 'importacion_deducible'}
    ))
    iva_intra_deducible = round2(sum(
        g['cuota_iva_deducible'] for g in gastos
        if (g.get('origen_fiscal') or default_gasto_origen(g['categoria'])) == 'ue'
        and (g.get('tratamiento_iva') or default_gasto_tratamiento(g['categoria'], g.get('origen_fiscal'))) == 'intracom_autorepercusion'
    ))
    c59_base = round2(sum(
        f['base_imponible'] for f in facturas
        if f['tipo_operacion'] == 'ue' and (f.get('clasificacion_fiscal') or default_invoice_classification('ue')) in {'servicio_ue_b2b', 'entrega_intracom'}
    ))
    c60_base = round2(sum(
        f['base_imponible'] for f in facturas
        if f['tipo_operacion'] == 'extraue' and (f.get('clasificacion_fiscal') or default_invoice_classification('extraue')) in {'exportacion_bienes', 'servicio_fuera_tai'}
    ))
    resultado_303 = round2(total_iva_devengado - iva_soportado)
    return {
        'iva_dev': iva_dev,
        'iva_dev_otros': iva_dev_otros,
        'iva_intra_compras': iva_intra_compras,
        'total_iva_devengado': total_iva_devengado,
        'iva_soportado': iva_soportado,
        'iva_intra_deducible': iva_intra_deducible,
        'c59_base': c59_base,
        'c60_base': c60_base,
        'resultado_303': resultado_303,
    }


def get_pagos_fraccionados_map(con, year):
    rows = con.execute(
        "SELECT trimestre, importe, notas FROM pagos_fraccionados_irpf WHERE year=? ORDER BY trimestre ASC",
        (year,),
    ).fetchall()
    return {row['trimestre']: dict(row) for row in rows}


def get_ajustes_130_map(con, year):
    rows = con.execute(
        "SELECT trimestre, minoracion_c13, negativos_previos_c15, deduccion_vivienda_c16, complementaria_c18, notas "
        "FROM ajustes_modelo_130 WHERE year=? ORDER BY trimestre ASC",
        (year,),
    ).fetchall()
    return {row['trimestre']: dict(row) for row in rows}


def compute_modelo_130_quarter(con, year, trimestre, *, pagos_map=None, ajustes_map=None, cache=None):
    pagos_map = pagos_map or {}
    ajustes_map = ajustes_map or {}
    cache = cache if cache is not None else {}
    if trimestre in cache:
        return cache[trimestre]

    _q_start, q_end = trimestre_bounds(year, trimestre)
    acc_start = f'{year}-01-01'
    facturas_acc = load_facturas_period(con, acc_start, q_end)
    gastos_acc = load_gastos_period(con, acc_start, q_end)
    lineas_acc = get_factura_lineas_map(con, facturas_acc)
    issues = collect_fiscal_issues(facturas_acc, lineas_acc, gastos_acc)

    ingresos_acc = round2(sum(f['base_imponible'] for f in facturas_acc))
    amort_anno = round2(total_amortizaciones_anno(year))
    gastos_base_acc = round2(sum(g['base_imponible'] * g['deducible_irpf_pct'] / 100 for g in gastos_acc) + amort_anno)
    rendimiento_prev = ingresos_acc - gastos_base_acc
    dificil_just = min(round2(max(0.0, rendimiento_prev) * 0.05), 2000.0)
    c02_total = round2(gastos_base_acc + dificil_just)
    c03 = round2(ingresos_acc - c02_total)
    c04 = round2(max(0.0, c03) * 0.20)
    retenciones_acc = round2(sum(f['cuota_irpf'] for f in facturas_acc))

    prev_c05_rows = []
    c05 = 0.0
    for prev_q in range(1, trimestre):
        if prev_q in pagos_map:
            componente = round2(pagos_map[prev_q]['importe'])
            prev_c05_rows.append({
                'trimestre': prev_q,
                'importe': componente,
                'notas': pagos_map[prev_q].get('notas', ''),
                'source': 'manual',
            })
        else:
            prev_calc = compute_modelo_130_quarter(
                con, year, prev_q, pagos_map=pagos_map, ajustes_map=ajustes_map, cache=cache
            )
            componente = round2(max(prev_calc['c07'], 0.0) - prev_calc['c16'])
            if componente < 0:
                componente = 0.0
            prev_c05_rows.append({
                'trimestre': prev_q,
                'importe': componente,
                'notas': 'Calculado automáticamente desde la casilla 07 positiva y la casilla 16 del trimestre.',
                'source': 'auto',
            })
        c05 += componente
    c05 = round2(c05)

    c07 = round2(c04 - c05 - retenciones_acc)
    c12 = round2(max(0.0, c07))
    ajustes = ajustes_map.get(trimestre, {})
    c13 = round2(to_float(ajustes.get('minoracion_c13'), 0))
    c14 = round2(c12 - c13)
    c15_requested = round2(to_float(ajustes.get('negativos_previos_c15'), 0))
    c15 = round2(min(max(0.0, c14), c15_requested))
    c16_requested = round2(to_float(ajustes.get('deduccion_vivienda_c16'), 0))
    c16 = round2(min(max(0.0, c14 - c15), c16_requested))
    c17 = round2(c14 - c15 - c16)
    c18 = round2(to_float(ajustes.get('complementaria_c18'), 0))
    c19 = round2(c17 - c18)

    data = {
        'year': year,
        'trimestre': trimestre,
        'facturas_acc': facturas_acc,
        'gastos_acc': gastos_acc,
        'ingresos_acc': ingresos_acc,
        'gastos_base_acc': gastos_base_acc,
        'dificil_just': dificil_just,
        'c02_total': c02_total,
        'c03_irpf': c03,
        'c04_irpf': c04,
        'retenciones_acc': retenciones_acc,
        'prev_pagos': c05,
        'prev_pagos_rows': prev_c05_rows,
        'c07': c07,
        'c12': c12,
        'c13': c13,
        'c14': c14,
        'c15': c15,
        'c16': c16,
        'c17': c17,
        'c18': c18,
        'resultado_130': c19,
        'ajustes_130': {
            'minoracion_c13': c13,
            'negativos_previos_c15': c15_requested,
            'deduccion_vivienda_c16': c16_requested,
            'complementaria_c18': c18,
            'notas': ajustes.get('notas', ''),
        },
        'issues_130': [issue for issue in issues if issue['blocks_130'] or issue['blocks_irpf']],
        'ready_130': not any(issue['blocks_130'] for issue in issues),
    }
    cache[trimestre] = data
    return data


def get_trimestre_data(year, trimestre):
    con = get_db()
    q_start, q_end = trimestre_bounds(year, trimestre)
    facturas_t = load_facturas_period(con, q_start, q_end)
    lineas_t = get_factura_lineas_map(con, facturas_t)
    gastos_t = load_gastos_period(con, q_start, q_end)
    issues = collect_fiscal_issues(facturas_t, lineas_t, gastos_t)
    data_303 = calculate_303_summary(facturas_t, lineas_t, gastos_t)
    pagos_map = get_pagos_fraccionados_map(con, year)
    ajustes_map = get_ajustes_130_map(con, year)
    quarter_130 = compute_modelo_130_quarter(
        con, year, trimestre, pagos_map=pagos_map, ajustes_map=ajustes_map, cache={}
    )
    con.close()

    config = cfg()
    return {
        'year': year,
        'trimestre': trimestre,
        'q_start': q_start,
        'q_end': q_end,
        'facturas': facturas_t,
        'gastos': gastos_t,
        'issues': issues,
        'issues_303': [issue for issue in issues if issue['blocks_303'] or issue['blocks_390']],
        'ready_303': not any(issue['blocks_303'] for issue in issues),
        'fiscal_scope': {
            'regimen_irpf': config.get('regimen_irpf', 'directa_simplificada'),
            'criterio_iva': config.get('criterio_iva', 'devengo_general'),
        },
        **data_303,
        **quarter_130,
    }


def get_annual_fiscal_data(year):
    con = get_db()
    start_date = f'{year}-01-01'
    end_date = f'{year}-12-31'
    facturas = load_facturas_period(con, start_date, end_date)
    lineas_map = get_factura_lineas_map(con, facturas)
    gastos = load_gastos_period(con, start_date, end_date)
    issues = collect_fiscal_issues(facturas, lineas_map, gastos)
    annual_303 = calculate_303_summary(facturas, lineas_map, gastos)
    pagos_map = get_pagos_fraccionados_map(con, year)
    ajustes_map = get_ajustes_130_map(con, year)
    cache = {}
    resultados_130 = [
        compute_modelo_130_quarter(con, year, trimestre, pagos_map=pagos_map, ajustes_map=ajustes_map, cache=cache)
        for trimestre in (1, 2, 3, 4)
    ]
    con.close()

    annual_irpf = resultados_130[-1]
    quarters_303 = [get_trimestre_data(year, trimestre) for trimestre in (1, 2, 3, 4)]
    return {
        'year': year,
        'issues': issues,
        'issues_390': [issue for issue in issues if issue['blocks_390']],
        'issues_irpf': [issue for issue in issues if issue['blocks_irpf']],
        'ready_390': not any(issue['blocks_390'] for issue in issues) and all(q['ready_303'] for q in quarters_303),
        'ready_irpf': not any(issue['blocks_irpf'] for issue in issues) and all(q['ready_130'] for q in quarters_303),
        'quarters_303': [
            {
                'trimestre': q['trimestre'],
                'resultado_303': q['resultado_303'],
                'iva_devengado': q['total_iva_devengado'],
                'iva_deducible': q['iva_soportado'],
                'ready_303': q['ready_303'],
            }
            for q in quarters_303
        ],
        'quarter_results_130': [
            {
                'trimestre': item['trimestre'],
                'resultado_130': item['resultado_130'],
                'c19': item['resultado_130'],
                'ready_130': item['ready_130'],
            }
            for item in resultados_130
        ],
        'pagos_130_presentados': round2(sum(max(item['resultado_130'], 0.0) for item in resultados_130)),
        'irpf_anual': {
            'ingresos': annual_irpf['ingresos_acc'],
            'gastos_base': annual_irpf['gastos_base_acc'],
            'dificil_just': annual_irpf['dificil_just'],
            'c02_total': annual_irpf['c02_total'],
            'rendimiento_neto': annual_irpf['c03_irpf'],
            'retenciones': annual_irpf['retenciones_acc'],
            'pagos_130': round2(sum(max(item['resultado_130'], 0.0) for item in resultados_130)),
        },
        **annual_303,
    }
