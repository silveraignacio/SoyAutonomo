"""Genera informe Excel fiscal con modelos 303, 130, 390 e IRPF anual de actividad"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter
import io

DARK_FILL  = PatternFill("solid", fgColor="1a1a2e")
RED_FILL   = PatternFill("solid", fgColor="e63946")
GRAY_FILL  = PatternFill("solid", fgColor="f0f0f5")
LIGHT_FILL = PatternFill("solid", fgColor="fafafa")
WHITE_FONT = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
MONEY = '#,##0.00 €'

def thin_border():
    side = Side(style='thin', color="CCCCCC")
    return Border(left=side, right=side, top=side, bottom=side)

def header_row(ws, row, values, fill=None):
    for col, val in enumerate(values, 1):
        c = ws.cell(row=row, column=col, value=val)
        c.font = WHITE_FONT
        c.fill = fill or DARK_FILL
        c.alignment = Alignment(horizontal='center', vertical='center')
        c.border = thin_border()

def data_row(ws, row, values, money_cols=None, alt=False):
    fill = LIGHT_FILL if alt else PatternFill("solid", fgColor="FFFFFF")
    money_cols = money_cols or []
    for col, val in enumerate(values, 1):
        c = ws.cell(row=row, column=col, value=val)
        c.fill = fill
        c.border = thin_border()
        c.alignment = Alignment(vertical='center')
        if col in money_cols and isinstance(val, (int, float)):
            c.number_format = MONEY

def generar_excel(data: dict, config: dict, solo_modelo: str = None) -> io.BytesIO:
    """Genera Excel fiscal. solo_modelo puede ser '303', '130', '390' o 'irpf'.
    Si es None se incluyen todos los modelos y los libros registro."""
    wb = Workbook()
    annual = data.get('annual', {})
    all_models = solo_modelo is None
    do303  = all_models or solo_modelo == '303'
    do130  = all_models or solo_modelo == '130'
    do390  = all_models or solo_modelo == '390'
    doIRPF = all_models or solo_modelo == 'irpf'

    # openpyxl creates one default sheet; use it for the first active model
    _sheets_created = [0]
    def _new_sheet(title):
        if _sheets_created[0] == 0:
            ws = wb.active
            ws.title = title
        else:
            ws = wb.create_sheet(title)
        _sheets_created[0] += 1
        return ws

    # ── HOJA: Modelo 303 ──────────────────────────────────────────────────────
    if do303:
        ws303 = _new_sheet(f"Modelo 303 - T{data['trimestre']}")
        ws303.column_dimensions['A'].width = 45
        ws303.column_dimensions['B'].width = 20
        ws303.column_dimensions['C'].width = 20
        r = 1
        ws303.merge_cells(f'A{r}:C{r}')
        c = ws303.cell(r, 1, f"MODELO 303 — IVA — {data['year']} T{data['trimestre']}  ({data['q_start']} a {data['q_end']})")
        c.font = Font(color="FFFFFF", bold=True, size=13)
        c.fill = DARK_FILL
        c.alignment = Alignment(horizontal='center', vertical='center')
        ws303.row_dimensions[r].height = 30
        r += 1
        ws303.merge_cells(f'A{r}:C{r}')
        c = ws303.cell(r, 1, config.get('nombre',''))
        c.font = BOLD; c.alignment = Alignment(horizontal='center')
        r += 2
        header_row(ws303, r, ['IVA DEVENGADO', 'Referencia', 'Importe'], RED_FILL)
        r += 1
        dev = data['iva_dev']
        items303 = [
            ("Operaciones interiores al 21% — base", "Bloque devengado", dev[21]['base']),
            ("Operaciones interiores al 21% — cuota", "Bloque devengado", dev[21]['cuota']),
            ("Operaciones interiores al 10% — base", "Bloque devengado", dev[10]['base']),
            ("Operaciones interiores al 10% — cuota", "Bloque devengado", dev[10]['cuota']),
            ("Operaciones interiores al 4% — base",  "Bloque devengado", dev[4]['base']),
            ("Operaciones interiores al 4% — cuota",  "Bloque devengado", dev[4]['cuota']),
            ("Compras intracomunitarias — base", "Autorepercusión", data['iva_intra_compras']['base']),
            ("Compras intracomunitarias — cuota", "Autorepercusión", data['iva_intra_compras']['cuota']),
        ]
        for i, (label, cas, val) in enumerate(items303):
            data_row(ws303, r, [label, cas, val], money_cols=[3], alt=i%2==0); r += 1
        if data.get('iva_dev_otros', {}).get('base') or data.get('iva_dev_otros', {}).get('cuota'):
            data_row(ws303, r, ['Tipos de IVA no estándar detectados', 'Revisión manual', data['iva_dev_otros']['base']], money_cols=[3], alt=True); r += 1
            data_row(ws303, r, ['Cuota asociada a tipos no estándar', 'Revisión manual', data['iva_dev_otros']['cuota']], money_cols=[3], alt=False); r += 1
        c = ws303.cell(r, 1, 'TOTAL IVA DEVENGADO (casilla 27)')
        c.font = BOLD; c.fill = GRAY_FILL; c.border = thin_border()
        c2 = ws303.cell(r, 2, '27'); c2.fill = GRAY_FILL; c2.border = thin_border(); c2.alignment = Alignment(horizontal='center')
        c3 = ws303.cell(r, 3, data['total_iva_devengado']); c3.number_format = MONEY; c3.font = BOLD; c3.fill = GRAY_FILL; c3.border = thin_border()
        r += 2
        header_row(ws303, r, ['IVA SOPORTADO DEDUCIBLE', 'Referencia', 'Importe'], RED_FILL); r += 1
        ded_items = [
            ('Cuotas soportadas operaciones interiores', 'Bloque deducible', data['iva_soportado'] - data['iva_intra_deducible']),
            ('Cuotas intracomunitarias deducibles', 'Bloque deducible', data['iva_intra_deducible']),
        ]
        for i, (label, cas, val) in enumerate(ded_items):
            data_row(ws303, r, [label, cas, val], money_cols=[3], alt=i%2==0); r += 1
        c = ws303.cell(r, 1, 'TOTAL IVA DEDUCIBLE (casilla 45)')
        c.font = BOLD; c.fill = GRAY_FILL; c.border = thin_border()
        c2 = ws303.cell(r, 2, '45'); c2.fill = GRAY_FILL; c2.border = thin_border(); c2.alignment = Alignment(horizontal='center')
        c3 = ws303.cell(r, 3, data['iva_soportado']); c3.number_format = MONEY; c3.font = BOLD; c3.fill = GRAY_FILL; c3.border = thin_border()
        r += 2
        header_row(ws303, r, ['RESULTADO MODELO 303', 'Casilla', 'Importe'], DARK_FILL); r += 1
        res_color = PatternFill("solid", fgColor="FFE0E3") if data['resultado_303'] > 0 else PatternFill("solid", fgColor="E0FFE3")
        c = ws303.cell(r, 1, f"Resultado (casilla 69) — {'A INGRESAR' if data['resultado_303']>0 else 'A COMPENSAR / DEVOLVER'}")
        c.font = Font(bold=True); c.fill = res_color; c.border = thin_border()
        c2 = ws303.cell(r, 2, '69'); c2.fill = res_color; c2.border = thin_border(); c2.alignment = Alignment(horizontal='center')
        c3 = ws303.cell(r, 3, data['resultado_303']); c3.number_format = MONEY; c3.font = Font(bold=True, size=12); c3.fill = res_color; c3.border = thin_border()
        r += 2
        header_row(ws303, r, ['CASILLAS INFORMATIVAS', 'Casilla', 'Importe']); r += 1
        for i, (label, cas, val) in enumerate([
            ('Entregas intracomunitarias de bienes y servicios', '59', data['c59_base']),
            ('Exportaciones y operaciones asimiladas (fuera UE)', '60', data['c60_base']),
        ]):
            data_row(ws303, r, [label, cas, val], money_cols=[3], alt=i%2==0); r += 1

    # ── HOJA: Modelo 130 ──────────────────────────────────────────────────────
    if do130:
        ws130 = _new_sheet(f"Modelo 130 - T{data['trimestre']}")
        ws130.column_dimensions['A'].width = 50
        ws130.column_dimensions['B'].width = 15
        ws130.column_dimensions['C'].width = 20
        r = 1
        ws130.merge_cells(f'A{r}:C{r}')
        c = ws130.cell(r, 1, f"MODELO 130 — IRPF PAGO FRACCIONADO — {data['year']} T{data['trimestre']}  (acumulado 1 ene – {data['q_end']})")
        c.font = Font(color="FFFFFF", bold=True, size=13); c.fill = DARK_FILL
        c.alignment = Alignment(horizontal='center', vertical='center')
        ws130.row_dimensions[r].height = 30
        r += 2
        ws130.merge_cells(f'A{r}:C{r}')
        c = ws130.cell(r, 1, '⚠️  BORRADOR PARA ESTIMACIÓN DIRECTA SIMPLIFICADA — DATOS ACUMULADOS DESDE EL 1 DE ENERO')
        c.font = Font(bold=True, color="E63946"); c.alignment = Alignment(horizontal='center')
        r += 2
        header_row(ws130, r, ['CONCEPTO', 'Casilla', 'Importe']); r += 1
        items130 = [
            ('Ingresos computables acumulados (desde 1 enero)', '01', data['ingresos_acc']),
            ('Gastos fiscalmente deducibles acumulados totales', '02', data['c02_total']),
            ('Rendimiento neto', '03', data['c03_irpf']),
            ('20% del rendimiento neto positivo', '04', data['c04_irpf']),
            ('Importe acumulado de trimestres anteriores', '05', -data.get('prev_pagos', 0)),
            ('Retenciones e ingresos a cuenta acumulados', '06', -data['retenciones_acc']),
            ('Resultado previo del fraccionado', '07', data['c07']),
            ('Resultado positivo tras límites', '12', data['c12']),
            ('Minoración manual', '13', -data['c13']),
            ('Resultado tras minoración', '14', data['c14']),
            ('Negativos previos aplicados', '15', -data['c15']),
            ('Deducción vivienda aplicada', '16', -data['c16']),
            ('Resultado tras deducciones', '17', data['c17']),
            ('Complementaria previa mismo período', '18', -data['c18']),
        ]
        for i, (label, cas, val) in enumerate(items130):
            data_row(ws130, r, [label, cas, val], money_cols=[3], alt=i%2==0); r += 1
        r += 1
        res_fill = PatternFill("solid", fgColor="FFE0E3") if data['resultado_130'] > 0 else PatternFill("solid", fgColor="E0E8FF")
        c = ws130.cell(r, 1, f"RESULTADO (casilla 19) — {'A INGRESAR' if data['resultado_130']>0 else 'NEGATIVO / CERO'}")
        c.font = Font(bold=True); c.fill = res_fill; c.border = thin_border()
        c2 = ws130.cell(r, 2, '19'); c2.fill = res_fill; c2.border = thin_border(); c2.alignment = Alignment(horizontal='center')
        c3 = ws130.cell(r, 3, data['resultado_130']); c3.number_format = MONEY; c3.font = Font(bold=True, size=12); c3.fill = res_fill; c3.border = thin_border()
        r += 2
        ws130.merge_cells(f'A{r}:C{r}')
        c = ws130.cell(r, 1, 'NOTA: El 130 sigue requiriendo validar manualmente cualquier supuesto especial fuera de este alcance.')
        c.font = Font(italic=True, color="888888", size=9); c.alignment = Alignment(wrap_text=True)
        ws130.row_dimensions[r].height = 25

    # ── HOJA: Incidencias (solo en exportación completa o modelos con issues) ─
    if all_models or solo_modelo in ('303', '130'):
        wsIssues = _new_sheet("Incidencias")
        wsIssues.column_dimensions['A'].width = 12
        wsIssues.column_dimensions['B'].width = 22
        wsIssues.column_dimensions['C'].width = 32
        wsIssues.column_dimensions['D'].width = 72
        header_row(wsIssues, 1, ['Nivel', 'Modelos', 'Título', 'Detalle'])
        issue_rows = data.get('issues', [])
        if issue_rows:
            for idx, issue in enumerate(issue_rows, 2):
                modelos_issue = []
                if issue.get('blocks_303'): modelos_issue.append('303')
                if issue.get('blocks_130'): modelos_issue.append('130')
                if issue.get('blocks_390'): modelos_issue.append('390')
                if issue.get('blocks_irpf'): modelos_issue.append('IRPF anual')
                data_row(wsIssues, idx, [
                    issue['level'].upper(),
                    ', '.join(modelos_issue) or 'Revisión',
                    issue['title'],
                    issue['detail'],
                ], alt=idx % 2 == 0)
        else:
            data_row(wsIssues, 2, ['OK', '—', 'Sin incidencias detectadas', ''], alt=False)

    # ── HOJA: Modelo 390 ──────────────────────────────────────────────────────
    if do390:
        ws390 = _new_sheet("Modelo 390")
        ws390.column_dimensions['A'].width = 46
        ws390.column_dimensions['B'].width = 18
        ws390.column_dimensions['C'].width = 18
        r = 1
        ws390.merge_cells(f'A{r}:C{r}')
        c = ws390.cell(r, 1, f"MODELO 390 — RESUMEN ANUAL IVA — {data['year']}")
        c.font = Font(color="FFFFFF", bold=True, size=13); c.fill = DARK_FILL
        c.alignment = Alignment(horizontal='center', vertical='center')
        r += 2
        if annual:
            header_row(ws390, r, ['CONCEPTO', 'Referencia', 'Importe'], RED_FILL); r += 1
            for idx, row390 in enumerate([
                ('IVA devengado anual', 'Resumen anual', annual.get('total_iva_devengado', 0)),
                ('IVA deducible anual', 'Resumen anual', annual.get('iva_soportado', 0)),
                ('Operaciones UE informativas', 'Casilla 59', annual.get('c59_base', 0)),
                ('Operaciones extra-UE informativas', 'Casilla 60', annual.get('c60_base', 0)),
                ('Resultado anual agregado', 'Cuadre interno', annual.get('resultado_303', 0)),
            ]):
                data_row(ws390, r, list(row390), money_cols=[3], alt=idx % 2 == 0); r += 1
            r += 1
            header_row(ws390, r, ['TRIMESTRE', 'RESULTADO 303', 'ESTADO']); r += 1
            for idx, quarter in enumerate(annual.get('quarters_303', [])):
                data_row(ws390, r, [f"T{quarter['trimestre']}", quarter['resultado_303'], 'OK' if quarter['ready_303'] else 'REVISAR'], money_cols=[2], alt=idx % 2 == 0); r += 1

    # ── HOJA: IRPF anual actividad ────────────────────────────────────────────
    if doIRPF:
        wsIRPF = _new_sheet("IRPF anual actividad")
        wsIRPF.column_dimensions['A'].width = 46
        wsIRPF.column_dimensions['B'].width = 18
        wsIRPF.column_dimensions['C'].width = 18
        r = 1
        wsIRPF.merge_cells(f'A{r}:C{r}')
        c = wsIRPF.cell(r, 1, f"BORRADOR ANUAL IRPF ACTIVIDAD — {data['year']}")
        c.font = Font(color="FFFFFF", bold=True, size=13); c.fill = DARK_FILL
        c.alignment = Alignment(horizontal='center', vertical='center')
        r += 2
        if annual:
            header_row(wsIRPF, r, ['CONCEPTO', 'Referencia', 'Importe']); r += 1
            for idx, irpf_row in enumerate([
                ('Ingresos del ejercicio', 'Actividad', annual.get('irpf_anual', {}).get('ingresos', 0)),
                ('Gastos base deducibles', 'Actividad', annual.get('irpf_anual', {}).get('gastos_base', 0)),
                ('Difícil justificación', 'Actividad', annual.get('irpf_anual', {}).get('dificil_just', 0)),
                ('Gastos totales de actividad', 'Actividad', annual.get('irpf_anual', {}).get('c02_total', 0)),
                ('Rendimiento neto anual', 'Actividad', annual.get('irpf_anual', {}).get('rendimiento_neto', 0)),
                ('Retenciones soportadas', 'Actividad', annual.get('irpf_anual', {}).get('retenciones', 0)),
                ('Pagos fraccionados 130', 'Actividad', annual.get('irpf_anual', {}).get('pagos_130', 0)),
            ]):
                data_row(wsIRPF, r, list(irpf_row), money_cols=[3], alt=idx % 2 == 0); r += 1

    # ── HOJAS de libros registro (solo en exportación completa) ───────────────
    if all_models:
        wsF = _new_sheet("Facturas emitidas")
        for col, w in [('A',16),('B',12),('C',25),('D',35),('E',14),('F',10),('G',14),('H',10),('I',14),('J',14),('K',14),('L',12)]:
            wsF.column_dimensions[col].width = w
        header_row(wsF, 1, ['Número','Fecha','Cliente','Concepto','Base Imp.','IVA %','Cuota IVA','IRPF %','Cuota IRPF','Total','Tipo op.','Estado'])
        for i, f in enumerate(data['facturas'], 2):
            data_row(wsF, i, [
                f['numero'], f['fecha'], f['cliente_nombre'] if f['cliente_nombre'] else '', f['concepto'],
                f['base_imponible'], f['tipo_iva'], f['cuota_iva'],
                f['tipo_irpf'], f['cuota_irpf'], f['total'],
                f['tipo_operacion'], f['estado']
            ], money_cols=[5,7,9,10], alt=i%2==0)

        wsG = _new_sheet("Gastos - Facturas recibidas")
        cols_g = [('Nº Fra.',14),('Fecha',12),('Proveedor',25),('Concepto',35),('Base Imp.',14),('IVA %',10),('Cuota IVA',14),('IVA Deducible',14),('Total',12),('Categoría',20),('IRPF deducible %',16)]
        for i, (h, w) in enumerate(cols_g, 1):
            wsG.column_dimensions[get_column_letter(i)].width = w
        header_row(wsG, 1, [c[0] for c in cols_g])
        for i, g in enumerate(data['gastos'], 2):
            data_row(wsG, i, [
                g['numero_factura'], g['fecha'], g['proveedor'], g['concepto'],
                g['base_imponible'], g['tipo_iva'], g['cuota_iva'], g['cuota_iva_deducible'],
                g['total'], g['categoria'], g['deducible_irpf_pct']
            ], money_cols=[5,7,8,9], alt=i%2==0)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
