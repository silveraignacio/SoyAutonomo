"""
Genera los Libros Registro en formato electrónico compatible con la AEAT.

Fuente normativa:
- Orden HAC/773/2019, de 28 de junio (BOE 17-julio-2019)
- Formato Electrónico Común Libros Registro IVA e IRPF, actualizado 01-01-2025
  https://sede.agenciatributaria.gob.es/static_files/Sede/.../Formato_Electronico_Comun_Libros_Registro_IVA_IRPF.pdf

Libros obligatorios en estimación directa simplificada (Art. 68 RIRPF):
  - Libro registro de ventas e ingresos / facturas expedidas  → pestaña EXPEDIDAS_INGRESOS
  - Libro registro de compras y gastos / facturas recibidas  → pestaña RECIBIDAS_GASTOS
  - Libro registro de bienes de inversión                    → pestaña BIENES-INVERSIÓN
  (+ provisiones y suplidos para actividades profesionales)

El nombre del fichero según la AEAT debe ser: YYYY_NIF_T_NombreOrazonSocial.xlsx
  donde T = libros unificados IVA+IRPF
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import io
from datetime import date

# Colores según estética neutra (no hay colores oficiales AEAT en el formato)
HEADER_FILL = PatternFill("solid", fgColor="1a1a2e")
ALT_FILL    = PatternFill("solid", fgColor="f5f5f8")
WHITE_FONT  = Font(color="FFFFFF", bold=True, size=9)
BODY_FONT   = Font(size=9)
BOLD_FONT   = Font(bold=True, size=9)
MONEY_FMT   = '#,##0.00'
DATE_FMT    = 'DD/MM/YYYY'

def _side():
    return Side(style='thin', color='CCCCCC')

def _border():
    s = _side()
    return Border(left=s, right=s, top=s, bottom=s)

def _hrow(ws, row, cols):
    for c, val in enumerate(cols, 1):
        cell = ws.cell(row=row, column=c, value=val)
        cell.font = WHITE_FONT
        cell.fill = HEADER_FILL
        cell.border = _border()
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[row].height = 30

def _drow(ws, row, values, money_cols=None, date_cols=None, alt=False):
    money_cols = money_cols or []
    date_cols = date_cols or []
    fill = ALT_FILL if alt else PatternFill("solid", fgColor="FFFFFF")
    for c, val in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=val)
        cell.fill = fill
        cell.border = _border()
        cell.font = BODY_FONT
        cell.alignment = Alignment(vertical='center')
        if c in money_cols:
            cell.number_format = MONEY_FMT
        if c in date_cols:
            cell.number_format = DATE_FMT

def _trimestre(fecha_str):
    m = int(fecha_str[5:7])
    return (m - 1) // 3 + 1

def _tipo_factura(f):
    """Tipo de factura: F=ordinaria, R=rectificativa, S=simplificada"""
    serie = f.get('serie', 'F')
    if serie == 'R': return 'R'
    return 'F'

def _clave_operacion_emitida(f):
    """
    Claves de operación para facturas emitidas según formato AEAT:
    S1=operación sujeta y no exenta, S2=sujeta no exenta con ISP,
    E1=exenta art.20, E5=exenta entregas intracomunitarias (art.25),
    E6=exenta por reglas de localización (art.69,70)
    """
    clasificacion = f.get('clasificacion_fiscal', '')
    if clasificacion == 'servicio_ue_b2b':
        return 'E6'
    if clasificacion == 'entrega_intracom':
        return 'E5'
    if clasificacion == 'exportacion_bienes':
        return 'E1'
    if clasificacion == 'servicio_fuera_tai':
        return 'E6'
    if clasificacion == 'sujeta_no_exenta':
        return 'S1'
    return 'REV'

def _clave_operacion_recibida(g):
    """Clave para facturas recibidas"""
    if g.get('origen_fiscal') == 'ue' and g.get('tratamiento_iva') == 'intracom_autorepercusion':
        return 'I'    # Adquisición intracomunitaria
    return 'F'        # Factura ordinaria

def generar_libros_excel(facturas, gastos, bienes, config, year):
    """
    Genera el Excel de libros registro en formato compatible AEAT.
    Nombre fichero: YYYY_NIF_T_RazonSocial.xlsx
    Pestañas: EXPEDIDAS_INGRESOS, RECIBIDAS_GASTOS, BIENES-INVERSIÓN
    """
    wb = Workbook()
    nif = config.get('nif', '')
    nombre = config.get('nombre', '')

    # ── PESTAÑA 1: EXPEDIDAS_INGRESOS ─────────────────────────────────────────
    # Libro registro de ventas e ingresos / facturas expedidas
    # Campos según Orden HAC/773/2019 y formato AEAT 2025
    ws1 = wb.active
    ws1.title = 'EXPEDIDAS_INGRESOS'

    # Cabecera informativa
    ws1.merge_cells('A1:S1')
    c = ws1.cell(1, 1, f'LIBRO REGISTRO DE VENTAS E INGRESOS / FACTURAS EXPEDIDAS · {year} · {nombre} · NIF: {nif}')
    c.font = Font(bold=True, size=10, color='1a1a2e')
    c.alignment = Alignment(horizontal='center', vertical='center')
    ws1.row_dimensions[1].height = 22

    ws1.merge_cells('A2:S2')
    c2 = ws1.cell(2, 1, 'Fuente: Orden HAC/773/2019 · Formato AEAT actualizado 01-01-2025 · Art. 68 RIRPF')
    c2.font = Font(italic=True, size=8, color='888888')
    c2.alignment = Alignment(horizontal='center')

    headers1 = [
        'Ejercicio', 'Periodo (T)', 'Fecha Exp.', 'Fecha Op.',
        'Tipo Fra.', 'Serie', 'Número Fra.',
        'NIF Destinatario', 'Nombre Destinatario', 'País Dest.',
        'Clave Op.', 'Concepto/Descripción',
        'Base Imp. (€)', 'Tipo IVA %', 'Cuota IVA (€)',
        'Tipo IRPF %', 'Cuota IRPF (€)', 'Total (€)',
        'Estado Cobro'
    ]
    _hrow(ws1, 3, headers1)

    # Anchos de columna
    widths1 = [8, 8, 11, 11, 8, 6, 16, 16, 25, 10, 8, 35, 13, 10, 13, 10, 13, 13, 12]
    for i, w in enumerate(widths1, 1):
        ws1.column_dimensions[get_column_letter(i)].width = w

    money_cols1 = [13, 15, 17, 18]

    totales = {'base': 0, 'iva': 0, 'irpf': 0, 'total': 0}
    for i, f in enumerate(facturas, 4):
        t = _trimestre(f['fecha'])
        row_vals = [
            year, t,
            f['fecha'], f.get('fecha_operacion') or f['fecha'],
            _tipo_factura(f), f.get('serie', 'F'), f['numero'],
            f.get('cliente_nif') or '', f.get('cliente_nombre') or '',
            f.get('cliente_pais') or 'ES',
            _clave_operacion_emitida(f),
            f['concepto'],
            f['base_imponible'], f.get('iva_resumen', f['tipo_iva']), f['cuota_iva'],
            f.get('irpf_resumen', f['tipo_irpf']), f['cuota_irpf'], f['total'],
            f.get('estado', 'emitida')
        ]
        _drow(ws1, i, row_vals, money_cols=money_cols1, alt=i % 2 == 0)
        totales['base'] += f['base_imponible']
        totales['iva'] += f['cuota_iva']
        totales['irpf'] += f['cuota_irpf']
        totales['total'] += f['total']

    # Fila de totales
    trow = len(facturas) + 4
    ws1.merge_cells(f'A{trow}:L{trow}')
    c = ws1.cell(trow, 1, f'TOTAL ({len(facturas)} facturas)')
    c.font = BOLD_FONT; c.fill = HEADER_FILL; c.font = WHITE_FONT
    c.alignment = Alignment(horizontal='right', vertical='center')
    for col, val in [(13, totales['base']), (15, totales['iva']), (17, totales['irpf']), (18, totales['total'])]:
        cell = ws1.cell(trow, col, round(val, 2))
        cell.font = WHITE_FONT; cell.fill = HEADER_FILL
        cell.number_format = MONEY_FMT; cell.border = _border()

    # ── PESTAÑA 2: RECIBIDAS_GASTOS ───────────────────────────────────────────
    # Libro registro de compras y gastos / facturas recibidas
    ws2 = wb.create_sheet('RECIBIDAS_GASTOS')

    ws2.merge_cells('A1:P1')
    c = ws2.cell(1, 1, f'LIBRO REGISTRO DE COMPRAS Y GASTOS / FACTURAS RECIBIDAS · {year} · {nombre} · NIF: {nif}')
    c.font = Font(bold=True, size=10, color='1a1a2e')
    c.alignment = Alignment(horizontal='center', vertical='center')
    ws2.row_dimensions[1].height = 22

    ws2.merge_cells('A2:P2')
    c2 = ws2.cell(2, 1, 'Fuente: Orden HAC/773/2019 · Formato AEAT actualizado 01-01-2025 · Art. 68 RIRPF')
    c2.font = Font(italic=True, size=8, color='888888')
    c2.alignment = Alignment(horizontal='center')

    headers2 = [
        'Ejercicio', 'Periodo (T)', 'Nº Recepción', 'Fecha Rec.', 'Fecha Fra.',
        'Nº Fra. Proveedor', 'Clave Op.',
        'NIF Proveedor', 'Nombre Proveedor',
        'Concepto/Descripción', 'Categoría',
        'Base Imp. (€)', 'Tipo IVA %', 'Cuota IVA (€)',
        'Cuota IVA Deducible (€)', 'Total (€)',
        'Deducible IRPF %'
    ]
    _hrow(ws2, 3, headers2)

    widths2 = [8, 8, 14, 11, 11, 18, 8, 16, 25, 35, 20, 13, 10, 13, 16, 13, 14]
    for i, w in enumerate(widths2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    money_cols2 = [12, 14, 15, 16]
    tot2 = {'base': 0, 'iva': 0, 'iva_ded': 0, 'total': 0}
    for i, g in enumerate(gastos, 4):
        t = _trimestre(g['fecha'])
        row_vals = [
            year, t,
            g.get('numero_recepcion') or '',
            g['fecha'], g['fecha'],
            g.get('numero_factura') or '',
            _clave_operacion_recibida(g),
            g.get('nif_proveedor') or '', g['proveedor'],
            g['concepto'], g.get('categoria', ''),
            g['base_imponible'], g['tipo_iva'], g['cuota_iva'],
            g['cuota_iva_deducible'], g['total'],
            g['deducible_irpf_pct']
        ]
        _drow(ws2, i, row_vals, money_cols=money_cols2, alt=i % 2 == 0)
        tot2['base'] += g['base_imponible']
        tot2['iva'] += g['cuota_iva']
        tot2['iva_ded'] += g['cuota_iva_deducible']
        tot2['total'] += g['total']

    trow2 = len(gastos) + 4
    ws2.merge_cells(f'A{trow2}:K{trow2}')
    c = ws2.cell(trow2, 1, f'TOTAL ({len(gastos)} facturas recibidas)')
    c.font = WHITE_FONT; c.fill = HEADER_FILL
    c.alignment = Alignment(horizontal='right', vertical='center')
    for col, val in [(12, tot2['base']), (14, tot2['iva']), (15, tot2['iva_ded']), (16, tot2['total'])]:
        cell = ws2.cell(trow2, col, round(val, 2))
        cell.font = WHITE_FONT; cell.fill = HEADER_FILL
        cell.number_format = MONEY_FMT; cell.border = _border()

    # ── PESTAÑA 3: BIENES-INVERSIÓN ───────────────────────────────────────────
    # Libro registro de bienes de inversión (Art. 68.7 RIRPF, Art. 107-110 LIVA)
    # Período de regularización: 5 años muebles, 10 años inmuebles
    ws3 = wb.create_sheet('BIENES-INVERSIÓN')

    ws3.merge_cells('A1:K1')
    c = ws3.cell(1, 1, f'LIBRO REGISTRO DE BIENES DE INVERSIÓN · {year} · {nombre} · NIF: {nif}')
    c.font = Font(bold=True, size=10, color='1a1a2e')
    c.alignment = Alignment(horizontal='center', vertical='center')
    ws3.row_dimensions[1].height = 22

    ws3.merge_cells('A2:K2')
    c2 = ws3.cell(2, 1,
        'IVA deducible en bienes de inversión se regulariza 5 años (muebles) o 10 años (inmuebles) — Art. 107-110 LIVA')
    c2.font = Font(italic=True, size=8, color='888888')
    c2.alignment = Alignment(horizontal='center')

    headers3 = [
        'Fecha Adquisición', 'Nº Fra. Proveedor', 'NIF Proveedor', 'Descripción Bien',
        'Base Imp. (€)', 'Cuota IVA (€)', 'IVA Deducible (€)',
        'Año Inicio Uso', 'Tipo Bien', 'Período Regulariz. (años)', 'Estado'
    ]
    _hrow(ws3, 3, headers3)

    widths3 = [14, 18, 16, 40, 14, 14, 14, 12, 12, 20, 12]
    for i, w in enumerate(widths3, 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    money_cols3 = [5, 6, 7]
    for i, b in enumerate(bienes, 4):
        tipo_bien = 'Inmueble' if b['base_imponible'] >= 50000 else 'Mueble'
        periodo = 10 if tipo_bien == 'Inmueble' else 5
        row_vals = [
            b['fecha'], b.get('numero_factura') or '',
            b.get('nif_proveedor') or '', b['concepto'],
            b['base_imponible'], b['cuota_iva'], b['cuota_iva_deducible'],
            b['fecha'][:4],
            tipo_bien, periodo, b.get('estado', '')
        ]
        _drow(ws3, i, row_vals, money_cols=money_cols3, alt=i % 2 == 0)

    if not bienes:
        ws3.merge_cells('A4:K4')
        c = ws3.cell(4, 1, 'Sin bienes de inversión registrados en este ejercicio')
        c.font = Font(italic=True, color='888888', size=9)
        c.alignment = Alignment(horizontal='center')

    # ── PESTAÑA 4: NOTAS LEGALES ──────────────────────────────────────────────
    ws4 = wb.create_sheet('NOTAS')
    ws4.column_dimensions['A'].width = 100
    notas = [
        ('LIBROS REGISTRO — INFORMACIÓN LEGAL', True),
        ('', False),
        ('Normativa aplicable:', True),
        ('· Art. 104 Ley 35/2006 IRPF — Obligación de llevar libros registro', False),
        ('· Art. 68 RD 439/2007 Reglamento IRPF — Contenido de los libros registro', False),
        ('· Orden HAC/773/2019 — Llevanza de libros registro en IRPF', False),
        ('· Arts. 62-70 RD 1624/1992 Reglamento IVA — Libros registro de IVA', False),
        ('· Formato electrónico AEAT actualizado 01-01-2025', False),
        ('', False),
        ('Libros obligatorios según tipo de actividad (estimación directa simplificada):', True),
        ('· Actividades EMPRESARIALES: ventas/ingresos, compras/gastos, bienes de inversión', False),
        ('· Actividades PROFESIONALES: ídem + provisiones de fondos y suplidos', False),
        ('· NO se exige contabilidad mercantil (libro diario, PGC) en estimación directa simplificada', False),
        ('', False),
        ('Plazos de conservación:', True),
        ('· A efectos tributarios: 4 años (prescripción)', False),
        ('· A efectos mercantiles: 6 años (Código de Comercio)', False),
        ('· Recomendación: conservar 6 años como mínimo', False),
        ('', False),
        ('Bienes de inversión — período de regularización del IVA:', True),
        ('· Bienes muebles: 5 años (a partir del año de inicio de utilización)', False),
        ('· Bienes inmuebles y terrenos: 10 años', False),
        ('· Base imponible mínima para considerarse bien de inversión: 3.005,06 € (Art. 108 LIVA)', False),
        ('', False),
        ('Gastos de difícil justificación (estimación directa simplificada):', True),
        ('· 2023: 7% del rendimiento neto positivo (máx. 2.000 €)', False),
        ('· 2024 en adelante: 5% del rendimiento neto positivo (máx. 2.000 €)', False),
        ('· Fuente: AEAT sede.agenciatributaria.gob.es (verificado marzo 2026)', False),
        ('', False),
        (f'Generado: {date.today().isoformat()} · NIF: {nif} · {nombre}', False),
    ]
    for i, (text, bold) in enumerate(notas, 1):
        c = ws4.cell(i, 1, text)
        c.font = Font(bold=bold, size=10 if bold else 9)
        ws4.row_dimensions[i].height = 16

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
