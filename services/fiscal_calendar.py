import calendar as _cal
from datetime import date

from extensions import get_db, cfg


def generar_obligaciones_year(year, mes_inicio=1, incluir_347=False,
                              trimestres_111=None, trimestres_115=None):
    """
    Genera las obligaciones fiscales estándar para el año dado.
    mes_inicio: primer mes con actividad en ese año (1-12). Trimestres anteriores se omiten.
    incluir_347: True si hay ops >3.005,06€ con algún tercero (se calcula fuera).
    trimestres_111: set de periodos ('T1'..'T4') donde el modelo 111 es obligatorio.
    trimestres_115: set de periodos ('T1'..'T4') donde el modelo 115 es obligatorio.
    """
    def _dlast(y, m, d):
        last = _cal.monthrange(y, m)[1]
        return date(y, m, min(d, last))

    # Último mes de cada trimestre: T1→3, T2→6, T3→9, T4→12
    TRIM_FIN = {'T1': 3, 'T2': 6, 'T3': 9, 'T4': 12}

    items = []

    trimestrales = [
        ('T1', date(year, 4, 20)),
        ('T2', date(year, 7, 20)),
        ('T3', date(year, 10, 20)),
        ('T4', date(year + 1, 1, 30)),
    ]
    for periodo, vencimiento in trimestrales:
        # Omitir trimestres cuyo período termina antes del mes de inicio
        if TRIM_FIN[periodo] < mes_inicio:
            continue
        items.append({'periodo': periodo, 'modelo': '303', 'nombre': 'IVA trimestral',
                      'descripcion': 'Liquidación trimestral del IVA', 'obligatorio': True,
                      'fecha_vencimiento': vencimiento.isoformat(), 'tipo': 'trimestral'})
        items.append({'periodo': periodo, 'modelo': '130', 'nombre': 'IRPF fraccionado',
                      'descripcion': 'Pago fraccionado IRPF — estimación directa simplificada', 'obligatorio': True,
                      'fecha_vencimiento': vencimiento.isoformat(), 'tipo': 'trimestral'})
        ob111 = bool(trimestres_111 and periodo in trimestres_111)
        ob115 = bool(trimestres_115 and periodo in trimestres_115)
        items.append({'periodo': periodo, 'modelo': '111', 'nombre': 'Retenciones profesionales',
                      'descripcion': 'Retenciones e ingresos a cuenta sobre pagos a profesionales con IRPF' if ob111
                                     else 'Solo obligatorio si pagas a profesionales con retención IRPF',
                      'obligatorio': ob111,
                      'fecha_vencimiento': vencimiento.isoformat(), 'tipo': 'trimestral'})
        items.append({'periodo': periodo, 'modelo': '115', 'nombre': 'Retenciones arrendamiento',
                      'descripcion': 'Retenciones sobre alquiler de local u oficina' if ob115
                                     else 'Solo obligatorio si tienes alquiler de local con retención IRPF',
                      'obligatorio': ob115,
                      'fecha_vencimiento': vencimiento.isoformat(), 'tipo': 'trimestral'})

    # Anuales — solo si hubo actividad en el año (mes_inicio <= 12)
    if mes_inicio <= 12:
        items.append({'periodo': 'Anual', 'modelo': '390', 'nombre': 'Resumen anual IVA',
                      'descripcion': f'Resumen anual del IVA — ejercicio {year}', 'obligatorio': True,
                      'fecha_vencimiento': date(year + 1, 1, 30).isoformat(), 'tipo': 'anual'})
        ob190 = bool(trimestres_111)
        ob180 = bool(trimestres_115)
        items.append({'periodo': 'Anual', 'modelo': '190', 'nombre': 'Resumen anual retenciones',
                      'descripcion': f'Resumen anual retenciones a profesionales — ejercicio {year}',
                      'obligatorio': ob190,
                      'fecha_vencimiento': _dlast(year + 1, 1, 31).isoformat(), 'tipo': 'anual'})
        items.append({'periodo': 'Anual', 'modelo': '180', 'nombre': 'Resumen anual arrendamientos',
                      'descripcion': f'Resumen anual retenciones de arrendamiento — ejercicio {year}',
                      'obligatorio': ob180,
                      'fecha_vencimiento': _dlast(year + 1, 1, 31).isoformat(), 'tipo': 'anual'})
        desc_347 = (f'Declaración anual operaciones con terceros >3.005,06 € — ejercicio {year}'
                    if incluir_347 else
                    f'Solo obligatorio si algún tercero supera 3.005,06 € en operaciones — ejercicio {year}')
        items.append({'periodo': 'Anual', 'modelo': '347', 'nombre': 'Operaciones con terceros',
                      'descripcion': desc_347, 'obligatorio': incluir_347,
                      'fecha_vencimiento': _dlast(year + 1, 2, 28).isoformat(), 'tipo': 'anual'})
        items.append({'periodo': 'Anual', 'modelo': '100', 'nombre': 'Declaración de la Renta',
                      'descripcion': f'IRPF anual — ejercicio {year} (campaña abril-junio {year+1})', 'obligatorio': True,
                      'fecha_vencimiento': date(year + 1, 6, 30).isoformat(), 'tipo': 'anual'})

    return items


def _tiene_ops_347(year):
    """True si algún NIF (cliente o proveedor) supera 3.005,06 € de operaciones en el año."""
    con = get_db()
    umbral = 3005.06
    row = con.execute("""
        SELECT c.nif, SUM(f.base_imponible) as total
        FROM facturas f JOIN clientes c ON f.cliente_id=c.id
        WHERE strftime('%Y',f.fecha)=? AND f.estado!='anulada'
          AND c.nif IS NOT NULL AND c.nif!=''
        GROUP BY c.nif HAVING total > ?
        LIMIT 1
    """, (str(year), umbral)).fetchone()
    if row:
        con.close()
        return True
    row2 = con.execute("""
        SELECT nif_proveedor, SUM(base_imponible) as total
        FROM gastos
        WHERE strftime('%Y',fecha)=? AND nif_proveedor IS NOT NULL AND nif_proveedor!=''
        GROUP BY nif_proveedor HAVING total > ?
        LIMIT 1
    """, (str(year), umbral)).fetchone()
    con.close()
    return bool(row2)


def _trimestres_con_categoria_irpf(year, categoria):
    """Devuelve set de periodos ('T1','T2','T3','T4') que tienen gastos en la categoría
    dada con retención IRPF (deducible_irpf_pct > 0)."""
    con = get_db()
    rows = con.execute(
        "SELECT fecha FROM gastos WHERE strftime('%Y',fecha)=? AND categoria=? AND deducible_irpf_pct > 0",
        (str(year), categoria)
    ).fetchall()
    con.close()
    result = set()
    for r in rows:
        try:
            m = int(r['fecha'][5:7])
            if m <= 3:   result.add('T1')
            elif m <= 6: result.add('T2')
            elif m <= 9: result.add('T3')
            else:        result.add('T4')
        except (ValueError, TypeError):
            pass
    return result


def _mes_inicio_actividad(config, year):
    """Devuelve el primer mes con actividad para el año dado (1-12), o 1 si no hay fecha."""
    fecha_str = config.get('fecha_inicio_actividad', '') or config.get('fecha_alta_reta', '')
    if not fecha_str:
        return 1
    try:
        alta = date.fromisoformat(fecha_str)
        if alta.year == year:
            return alta.month
        elif alta.year > year:
            return 13  # sin actividad ese año
    except ValueError:
        pass
    return 1


def fiscal_alerts():
    today = date.today()
    year = today.year
    config = cfg()
    alerts = []

    for y in (year - 1, year):
        mes_ini = _mes_inicio_actividad(config, y)
        incluir_347 = _tiene_ops_347(y)
        t111 = _trimestres_con_categoria_irpf(y, 'profesionales')
        t115 = _trimestres_con_categoria_irpf(y, 'alquiler')
        items = generar_obligaciones_year(y, mes_inicio=mes_ini, incluir_347=incluir_347,
                                          trimestres_111=t111, trimestres_115=t115)
        for item in items:
            if not item['obligatorio'] and item['modelo'] in ('111', '115', '180', '190'):
                continue
            if item['modelo'] == '347' and not incluir_347:
                continue
            dl = date.fromisoformat(item['fecha_vencimiento'])
            diff = (dl - today).days
            if -7 <= diff <= 45:
                alerts.append({
                    'days': diff,
                    'period': item['periodo'],
                    'models': item['modelo'],
                    'modelo_nombre': item['nombre'],
                    'date': dl.strftime('%d/%m/%Y'),
                    'urgent': diff <= 7,
                    'overdue': diff < 0,
                    'obligatorio': item['obligatorio'],
                })

    alerts.sort(key=lambda a: a['days'])
    return alerts[:8]
