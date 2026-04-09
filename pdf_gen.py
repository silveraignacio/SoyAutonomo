"""Genera PDFs de facturas usando ReportLab"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
import io
import os
from PIL import Image as PILImage

DARK = colors.HexColor('#1a1a2e')
ACCENT = colors.HexColor('#e63946')
LIGHT_GRAY = colors.HexColor('#f5f5f5')
MID_GRAY = colors.HexColor('#888888')
WHITE = colors.white

def generar_pdf_factura(factura: dict, config: dict) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    s_normal = ParagraphStyle('normal', fontName='Helvetica', fontSize=9, leading=12)
    s_small = ParagraphStyle('small', fontName='Helvetica', fontSize=8, leading=10, textColor=MID_GRAY)
    s_bold = ParagraphStyle('bold', fontName='Helvetica-Bold', fontSize=9, leading=12)
    s_title = ParagraphStyle('title', fontName='Helvetica-Bold', fontSize=22, textColor=DARK)
    s_right = ParagraphStyle('right', fontName='Helvetica', fontSize=9, alignment=TA_RIGHT)
    s_right_bold = ParagraphStyle('right_bold', fontName='Helvetica-Bold', fontSize=10, alignment=TA_RIGHT)

    story = []

    # ── HEADER ──────────────────────────────────────────────────────────────
    logo_block = Paragraph(f"<b>{config.get('nombre','')}</b>", ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=14, textColor=DARK))
    logo_path = config.get('logo_path', '')
    if logo_path:
        abs_logo_path = logo_path if os.path.isabs(logo_path) else os.path.join(os.path.dirname(__file__), 'static', logo_path)
        if os.path.exists(abs_logo_path):
            try:
                with PILImage.open(abs_logo_path) as test_img:
                    test_img.load()
                logo = Image(abs_logo_path)
                nat_w, nat_h = logo.drawWidth, logo.drawHeight
                ratio = min((1.6 * cm) / nat_h, (5.5 * cm) / nat_w)
                logo.drawWidth = nat_w * ratio
                logo.drawHeight = nat_h * ratio
                logo_block = logo
            except Exception:
                pass

    header_data = [[
        logo_block,
        Paragraph(f"<font color='#e63946'><b>FACTURA</b></font>", ParagraphStyle('f', fontName='Helvetica-Bold', fontSize=22, textColor=ACCENT, alignment=TA_RIGHT)),
    ]]
    t = Table(header_data, colWidths=[10*cm, 7*cm])
    t.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('BOTTOMPADDING', (0,0),(-1,-1), 8)]))
    story.append(t)

    # Emisor info as single paragraph with line breaks
    import json as _json
    emisor_lines = []
    for line in [config.get('nif',''), config.get('direccion',''),
                 f"{config.get('cp','')} {config.get('ciudad','')}".strip(),
                 config.get('pais','España'), config.get('email',''), config.get('telefono','')]:
        if line and line.strip():
            emisor_lines.append(line)
    try:
        epigrafes = _json.loads(config.get('epigrafe_iae') or '[]')
        if isinstance(epigrafes, list):
            for ep in epigrafes:
                if ep and ep.strip():
                    emisor_lines.append(f"Epígrafe IAE: {ep}")
        elif isinstance(epigrafes, str) and epigrafes.strip():
            emisor_lines.append(f"Epígrafe IAE: {epigrafes}")
    except (ValueError, TypeError):
        if config.get('epigrafe_iae','').strip():
            emisor_lines.append(f"Epígrafe IAE: {config['epigrafe_iae']}")
    emisor_para = Paragraph('<br/>'.join(emisor_lines), s_small)

    num_lines = [f"<b>Nº:</b> {factura.get('numero','')}", f"<b>Fecha:</b> {factura.get('fecha','')}"]
    if factura.get('fecha_operacion'):
        num_lines.append(f"<b>Fecha operación:</b> {factura['fecha_operacion']}")
    if factura.get('serie') == 'R' and factura.get('factura_rectificada_numero'):
        num_lines.append(f"<b>Rectifica:</b> {factura['factura_rectificada_numero']}")
    if factura.get('serie') == 'R' and factura.get('tipo_rectificativa'):
        num_lines.append(f"<b>Tipo rectificativa:</b> {factura['tipo_rectificativa']}")
    num_para = Paragraph('<br/>'.join(num_lines), s_normal)

    t2 = Table([[emisor_para, num_para]], colWidths=[10*cm, 7*cm])
    t2.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('BOTTOMPADDING', (0,0),(-1,-1),8)]))
    story.append(t2)
    story.append(Spacer(1, 0.5*cm))

    # ── DIVIDER ──────────────────────────────────────────────────────────────
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 0.5*cm))

    # ── CLIENTE ──────────────────────────────────────────────────────────────
    cli_parts = ['<b>FACTURAR A:</b>']
    for line in [factura.get('c_nombre',''), factura.get('c_nif',''),
                 factura.get('c_dir',''),
                 f"{factura.get('c_cp','')} {factura.get('c_ciudad','')}".strip(),
                 factura.get('c_pais','')]:
        if line and line.strip():
            cli_parts.append(line)
    cliente_para = Paragraph('<br/>'.join(cli_parts), s_normal)

    t3 = Table([[cliente_para, '']], colWidths=[10*cm, 7*cm])
    t3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,0), LIGHT_GRAY),
        ('PADDING', (0,0), (0,0), 8),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t3)
    story.append(Spacer(1, 0.6*cm))

    # ── LINEAS DE FACTURA ─────────────────────────────────────────────────────
    lineas = factura.get('lineas') or [{
        'descripcion': factura.get('concepto', ''),
        'cantidad': 1,
        'precio_unitario': factura.get('base_imponible', 0),
        'base_imponible': factura.get('base_imponible', 0),
        'tipo_iva': factura.get('tipo_iva', 0),
        'cuota_iva': factura.get('cuota_iva', 0),
        'total': round(float(factura.get('base_imponible', 0)) + float(factura.get('cuota_iva', 0)), 2),
    }]

    concepto_rows = [[
        Paragraph('<b>Descripción</b>', s_bold),
        Paragraph('<b>Cant.</b>', ParagraphStyle('rh1', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Precio/u.</b>', ParagraphStyle('rh2', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Base</b>', ParagraphStyle('rh3', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>IVA</b>', ParagraphStyle('rh4', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Total línea</b>', ParagraphStyle('rh5', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
    ]]
    for linea in lineas:
        concepto_rows.append([
            Paragraph(linea.get('descripcion', ''), s_normal),
            Paragraph(f"{float(linea.get('cantidad', 0)):.2f}", s_right),
            Paragraph(f"{float(linea.get('precio_unitario', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('base_imponible', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('cuota_iva', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('total', 0)):.2f} €", s_right),
        ])
    ct = Table(concepto_rows, colWidths=[8.1*cm, 1.5*cm, 2.1*cm, 2.0*cm, 1.6*cm, 2.2*cm])
    ct.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), DARK),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT_GRAY]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(ct)
    story.append(Spacer(1, 0.4*cm))

    # ── TOTALES ──────────────────────────────────────────────────────────────
    tipo_op = factura.get('tipo_operacion', 'nacional')
    base = sum(float(linea.get('base_imponible', 0)) for linea in lineas)
    cuota_iva = sum(float(linea.get('cuota_iva', 0)) for linea in lineas)
    tipo_irpf = float(factura.get('tipo_irpf', 0) or 0)
    cuota_irpf = float(factura.get('cuota_irpf', 0) or 0)
    total = sum(float(linea.get('total', 0)) for linea in lineas)
    total = total - cuota_irpf

    totales = [[Paragraph('Base imponible', s_right), Paragraph(f'{base:.2f} €', s_right_bold)]]
    if tipo_op == 'nacional' and cuota_iva > 0:
        totales.append([Paragraph('IVA', s_right), Paragraph(f'{cuota_iva:.2f} €', s_right)])
    if cuota_irpf != 0:
        label = f'Retención IRPF ({tipo_irpf:.0f}%)' if tipo_irpf > 0 else 'Retención IRPF'
        irpf_value = f"−{cuota_irpf:.2f} €" if cuota_irpf > 0 else f"+{abs(cuota_irpf):.2f} €"
        totales.append([Paragraph(label, s_right), Paragraph(irpf_value, s_right)])
    totales.append([
        Paragraph('<b>TOTAL</b>', ParagraphStyle('tb', fontName='Helvetica-Bold', fontSize=11, alignment=TA_RIGHT, textColor=ACCENT)),
        Paragraph(f'<b>{total:.2f} €</b>', ParagraphStyle('tv', fontName='Helvetica-Bold', fontSize=12, alignment=TA_RIGHT, textColor=ACCENT)),
    ])

    tt = Table(totales, colWidths=[9*cm, 8*cm])
    tt.setStyle(TableStyle([
        ('LINEABOVE', (0,-1), (-1,-1), 1.5, ACCENT),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(tt)

    # ── NOTA LEGAL / MENCIONES ────────────────────────────────────────────────
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=MID_GRAY))
    story.append(Spacer(1, 0.3*cm))

    clasificacion = factura.get('clasificacion_fiscal', '')
    if tipo_op == 'ue' and clasificacion != 'servicio_ue_b2c':
        story.append(Paragraph(
            "Operación no sujeta al IVA por aplicación del art. 69 de la Ley 37/1992 del Impuesto sobre el Valor Añadido (inversión del sujeto pasivo).",
            s_small))
    elif tipo_op == 'extraue':
        story.append(Paragraph(
            "Operación exenta de IVA por aplicación del art. 21 de la Ley 37/1992 del Impuesto sobre el Valor Añadido.",
            s_small))

    if config.get('iban'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Datos bancarios: {config['iban']}", s_small))

    if config.get('pie_factura'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(config['pie_factura'], s_small))

    if factura.get('notas'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Notas: {factura['notas']}", s_small))
    if factura.get('serie') == 'R' and factura.get('motivo_rectificacion'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Motivo de rectificación: {factura['motivo_rectificacion']}", s_small))
    if factura.get('serie') == 'R' and factura.get('metodo_rectificacion'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Método de rectificación: {factura['metodo_rectificacion']}", s_small))

    doc.build(story)
    buf.seek(0)
    return buf


BLUE = colors.HexColor('#1d4ed8')
BLUE_LIGHT = colors.HexColor('#eff6ff')
GREEN = colors.HexColor('#15803d')

def generar_pdf_presupuesto(presupuesto: dict, config: dict) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    s_normal = ParagraphStyle('normal', fontName='Helvetica', fontSize=9, leading=12)
    s_small  = ParagraphStyle('small',  fontName='Helvetica', fontSize=8, leading=10, textColor=MID_GRAY)
    s_bold   = ParagraphStyle('bold',   fontName='Helvetica-Bold', fontSize=9, leading=12)
    s_title  = ParagraphStyle('title',  fontName='Helvetica-Bold', fontSize=22, textColor=DARK)
    s_right  = ParagraphStyle('right',  fontName='Helvetica', fontSize=9, alignment=TA_RIGHT)
    s_right_bold = ParagraphStyle('right_bold', fontName='Helvetica-Bold', fontSize=10, alignment=TA_RIGHT)

    story = []

    # ── HEADER ──────────────────────────────────────────────────────────────
    logo_block = Paragraph(f"<b>{config.get('nombre','')}</b>",
                           ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=14, textColor=DARK))
    logo_path = config.get('logo_path', '')
    if logo_path:
        abs_logo_path = logo_path if os.path.isabs(logo_path) else os.path.join(os.path.dirname(__file__), 'static', logo_path)
        if os.path.exists(abs_logo_path):
            try:
                with PILImage.open(abs_logo_path) as test_img:
                    test_img.load()
                logo = Image(abs_logo_path)
                nat_w, nat_h = logo.drawWidth, logo.drawHeight
                ratio = min((1.6 * cm) / nat_h, (5.5 * cm) / nat_w)
                logo.drawWidth = nat_w * ratio
                logo.drawHeight = nat_h * ratio
                logo_block = logo
            except Exception:
                pass

    header_data = [[
        logo_block,
        Paragraph("<font color='#1d4ed8'><b>PRESUPUESTO</b></font>",
                  ParagraphStyle('ph', fontName='Helvetica-Bold', fontSize=22, textColor=BLUE, alignment=TA_RIGHT)),
    ]]
    t = Table(header_data, colWidths=[10*cm, 7*cm])
    t.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('BOTTOMPADDING', (0,0),(-1,-1), 8)]))
    story.append(t)

    emisor_lines = []
    for line in [config.get('nif',''), config.get('direccion',''),
                 f"{config.get('cp','')} {config.get('ciudad','')}".strip(),
                 config.get('pais','España'), config.get('email',''), config.get('telefono','')]:
        if line and line.strip():
            emisor_lines.append(line)
    emisor_para = Paragraph('<br/>'.join(emisor_lines), s_small)

    num_lines = [
        f"<b>Nº:</b> {presupuesto.get('numero','')}",
        f"<b>Fecha:</b> {presupuesto.get('fecha','')}",
    ]
    if presupuesto.get('fecha_validez'):
        num_lines.append(f"<b>Válido hasta:</b> <font color='#dc2626'>{presupuesto['fecha_validez']}</font>")
    num_para = Paragraph('<br/>'.join(num_lines), s_normal)

    t2 = Table([[emisor_para, num_para]], colWidths=[10*cm, 7*cm])
    t2.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('BOTTOMPADDING', (0,0),(-1,-1), 8)]))
    story.append(t2)
    story.append(Spacer(1, 0.5*cm))

    story.append(HRFlowable(width='100%', thickness=2, color=BLUE))
    story.append(Spacer(1, 0.5*cm))

    # ── CLIENTE ──────────────────────────────────────────────────────────────
    cli_parts = ['<b>PRESUPUESTO PARA:</b>']
    for line in [presupuesto.get('c_nombre','') or presupuesto.get('cliente_nombre',''),
                 presupuesto.get('c_nif',''),
                 presupuesto.get('c_dir',''),
                 f"{presupuesto.get('c_cp','')} {presupuesto.get('c_ciudad','')}".strip(),
                 presupuesto.get('c_pais','')]:
        if line and line.strip():
            cli_parts.append(line)
    cliente_para = Paragraph('<br/>'.join(cli_parts), s_normal)

    t3 = Table([[cliente_para, '']], colWidths=[10*cm, 7*cm])
    t3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,0), BLUE_LIGHT),
        ('PADDING', (0,0), (0,0), 8),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t3)
    story.append(Spacer(1, 0.6*cm))

    # ── LINEAS ───────────────────────────────────────────────────────────────
    lineas = presupuesto.get('lineas') or [{
        'descripcion': presupuesto.get('concepto', ''),
        'cantidad': 1,
        'precio_unitario': presupuesto.get('base_imponible', 0),
        'base_imponible': presupuesto.get('base_imponible', 0),
        'tipo_iva': presupuesto.get('tipo_iva', 0),
        'cuota_iva': presupuesto.get('cuota_iva', 0),
        'total': round(float(presupuesto.get('base_imponible', 0)) + float(presupuesto.get('cuota_iva', 0)), 2),
    }]

    concepto_rows = [[
        Paragraph('<b>Descripción</b>', s_bold),
        Paragraph('<b>Cant.</b>',    ParagraphStyle('rh1', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Precio/u.</b>', ParagraphStyle('rh2', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Base</b>',      ParagraphStyle('rh3', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>IVA</b>',       ParagraphStyle('rh4', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
        Paragraph('<b>Total línea</b>', ParagraphStyle('rh5', fontName='Helvetica-Bold', fontSize=8, alignment=TA_RIGHT)),
    ]]
    for linea in lineas:
        concepto_rows.append([
            Paragraph(linea.get('descripcion', ''), s_normal),
            Paragraph(f"{float(linea.get('cantidad', 0)):.2f}", s_right),
            Paragraph(f"{float(linea.get('precio_unitario', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('base_imponible', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('cuota_iva', 0)):.2f} €", s_right),
            Paragraph(f"{float(linea.get('total', 0)):.2f} €", s_right),
        ])
    ct = Table(concepto_rows, colWidths=[8.1*cm, 1.5*cm, 2.1*cm, 2.0*cm, 1.6*cm, 2.2*cm])
    ct.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), BLUE),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, BLUE_LIGHT]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(ct)
    story.append(Spacer(1, 0.4*cm))

    # ── TOTALES ──────────────────────────────────────────────────────────────
    tipo_op = presupuesto.get('tipo_operacion', 'nacional')
    base = sum(float(l.get('base_imponible', 0)) for l in lineas)
    cuota_iva = sum(float(l.get('cuota_iva', 0)) for l in lineas)
    tipo_irpf = float(presupuesto.get('tipo_irpf', 0) or 0)
    cuota_irpf = float(presupuesto.get('cuota_irpf', 0) or 0)
    total = sum(float(l.get('total', 0)) for l in lineas) - cuota_irpf

    totales = [[Paragraph('Base imponible', s_right), Paragraph(f'{base:.2f} €', s_right_bold)]]
    if tipo_op == 'nacional' and cuota_iva > 0:
        totales.append([Paragraph('IVA', s_right), Paragraph(f'{cuota_iva:.2f} €', s_right)])
    if cuota_irpf != 0:
        label = f'Retención IRPF ({tipo_irpf:.0f}%)' if tipo_irpf > 0 else 'Retención IRPF'
        totales.append([Paragraph(label, s_right),
                        Paragraph(f"−{cuota_irpf:.2f} €" if cuota_irpf > 0 else f"+{abs(cuota_irpf):.2f} €", s_right)])
    totales.append([
        Paragraph('<b>TOTAL PRESUPUESTO</b>',
                  ParagraphStyle('tb', fontName='Helvetica-Bold', fontSize=11, alignment=TA_RIGHT, textColor=BLUE)),
        Paragraph(f'<b>{total:.2f} €</b>',
                  ParagraphStyle('tv', fontName='Helvetica-Bold', fontSize=12, alignment=TA_RIGHT, textColor=BLUE)),
    ])
    tt = Table(totales, colWidths=[9*cm, 8*cm])
    tt.setStyle(TableStyle([
        ('LINEABOVE', (0,-1), (-1,-1), 1.5, BLUE),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(tt)

    # ── PIE ──────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=MID_GRAY))
    story.append(Spacer(1, 0.3*cm))

    if tipo_op == 'ue':
        story.append(Paragraph(
            "Operación no sujeta al IVA por aplicación del art. 69 de la Ley 37/1992 del IVA (inversión del sujeto pasivo).", s_small))
    elif tipo_op == 'extraue':
        story.append(Paragraph(
            "Operación exenta de IVA por aplicación del art. 21 de la Ley 37/1992 del IVA.", s_small))

    if presupuesto.get('fecha_validez'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            f"<b>Este presupuesto tiene validez hasta el {presupuesto['fecha_validez']}.</b> "
            "Pasada esta fecha, los precios y condiciones podrían variar.", s_small))

    if presupuesto.get('condiciones'):
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph('<b>Condiciones:</b>', s_small))
        story.append(Spacer(1, 0.1*cm))
        story.append(Paragraph(presupuesto['condiciones'], s_small))

    if config.get('iban'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Datos bancarios: {config['iban']}", s_small))

    if presupuesto.get('notas'):
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"Notas: {presupuesto['notas']}", s_small))

    doc.build(story)
    buf.seek(0)
    return buf
