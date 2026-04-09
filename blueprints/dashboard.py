import json
from flask import render_template, redirect, url_for, request
from datetime import date, timedelta

from extensions import get_db, cfg
from constants import CATEGORIAS
from utils import round2
from services.invoice_lines import get_factura_lineas_map, totals_from_invoice_lines
from services.payments import enrich_facturas_with_payment_data
from services.fiscal_calendar import fiscal_alerts
from services.fiscal_reports import compute_modelo_130_quarter
from services.invoice_fiscal import missing_invoice_config_fields


def register(app):
    @app.route('/', endpoint='dashboard')
    def dashboard():
        config = cfg()
        if missing_invoice_config_fields(config) and config.get('setup_skipped', '0') != '1':
            return redirect(url_for('setup_negocio'))
        con = get_db()
        today = date.today()
        year = today.year

        ingresos = con.execute(
            "SELECT COALESCE(SUM(base_imponible),0) as s FROM facturas WHERE strftime('%Y',fecha)=? AND estado!='anulada'",
            (str(year),)
        ).fetchone()['s']

        gastos_total = con.execute(
            "SELECT COALESCE(SUM(base_imponible * deducible_irpf_pct/100),0) as s FROM gastos WHERE strftime('%Y',fecha)=?",
            (str(year),)
        ).fetchone()['s']

        iva_repercutido = con.execute(
            "SELECT COALESCE(SUM(cuota_iva),0) as s FROM facturas WHERE strftime('%Y',fecha)=? AND estado!='anulada' AND tipo_operacion='nacional'",
            (str(year),)
        ).fetchone()['s']

        iva_soportado = con.execute(
            "SELECT COALESCE(SUM(cuota_iva_deducible),0) as s FROM gastos WHERE strftime('%Y',fecha)=?",
            (str(year),)
        ).fetchone()['s']

        facturas_rows = con.execute(
            "SELECT f.*, c.nombre as cliente_nombre FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id ORDER BY fecha DESC, id DESC"
        ).fetchall()
        facturas_enriched = enrich_facturas_with_payment_data(con, facturas_rows, today=today)
        facturas_recientes = facturas_enriched[:5]
        pendientes = [
            f for f in facturas_enriched
            if f['estado_real'] in ('emitida', 'parcial', 'vencida') and f['pendiente_total'] > 0
        ]
        pendientes.sort(key=lambda f: (f.get('fecha_vencimiento') or '9999-12-31', f['fecha']))
        pendientes = pendientes[:5]
        pendiente_total = round2(sum(f['pendiente_total'] for f in facturas_enriched if f['estado_real'] in ('emitida', 'parcial', 'vencida')))
        vencidas_count = sum(1 for f in facturas_enriched if f['estado_real'] == 'vencida')

        chart_data = []
        for i in range(11, -1, -1):
            d = today.replace(day=1) - timedelta(days=i*30)
            m = d.strftime('%Y-%m')
            ing = con.execute(
                "SELECT COALESCE(SUM(base_imponible),0) as s FROM facturas WHERE strftime('%Y-%m',fecha)=? AND estado!='anulada'", (m,)
            ).fetchone()['s']
            gst = con.execute(
                "SELECT COALESCE(SUM(base_imponible),0) as s FROM gastos WHERE strftime('%Y-%m',fecha)=?", (m,)
            ).fetchone()['s']
            chart_data.append({'mes': d.strftime('%b %y'), 'ingresos': round2(ing), 'gastos': round2(gst)})

        cat_rows = con.execute(
            "SELECT categoria, COALESCE(SUM(base_imponible * deducible_irpf_pct/100),0) as s "
            "FROM gastos WHERE strftime('%Y',fecha)=? GROUP BY categoria ORDER BY s DESC",
            (str(year),)
        ).fetchall()
        cat_labels_map = dict(CATEGORIAS)
        gastos_cat_data = [
            {'cat': cat_labels_map.get(r['categoria'], r['categoria']), 'total': round2(r['s'])}
            for r in cat_rows if r['s'] > 0
        ]

        trimestre_actual = (today.month - 1) // 3 + 1
        try:
            t130 = compute_modelo_130_quarter(con, year, trimestre_actual)
            fiscal_trimestre = {
                'trimestre': trimestre_actual,
                'ingresos_acc': t130['ingresos_acc'],
                'gastos_acc': t130['c02_total'],
                'retenciones': t130['retenciones_acc'],
                'resultado_130': t130['c12'],
                'resultado_303': round2(iva_repercutido - iva_soportado),
            }
        except Exception:
            fiscal_trimestre = None

        con.close()
        return render_template('dashboard.html',
            cfg=config,
            ingresos=round2(ingresos),
            gastos=round2(gastos_total),
            beneficio=round2(ingresos - gastos_total),
            iva_pendiente=round2(iva_repercutido - iva_soportado),
            pendiente_total=pendiente_total,
            vencidas_count=vencidas_count,
            facturas_recientes=facturas_recientes,
            pendientes=pendientes,
            alerts=fiscal_alerts(),
            chart_data=json.dumps(chart_data),
            gastos_cat_data=json.dumps(gastos_cat_data),
            gastos_cat_list=gastos_cat_data,
            fiscal_trimestre=fiscal_trimestre,
            today=today,
        )
