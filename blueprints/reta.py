from flask import render_template, request, redirect, url_for, flash
from datetime import date

from extensions import get_db, cfg
from constants import RETA_TRAMOS, RETA_TARIFA_PLANA, MESES_ES
from utils import round2
from services.reta import reta_calcular_estimacion
from services.uploads import save_uploaded_file


def register(app):
    @app.route('/reta', endpoint='reta')
    def reta():
        year = int(request.args.get('year', date.today().year))
        config = cfg()
        con = get_db()

        pagos_rows = con.execute(
            "SELECT * FROM pagos_reta WHERE year=? ORDER BY mes", (year,)
        ).fetchall()
        pagos_map = {r['mes']: dict(r) for r in pagos_rows}

        years_rows = con.execute(
            "SELECT DISTINCT year FROM pagos_reta ORDER BY year DESC"
        ).fetchall()
        years = sorted({r['year'] for r in years_rows} | {date.today().year}, reverse=True)

        con.close()

        estimacion = reta_calcular_estimacion(year)

        today = date.today()
        fecha_alta_str = config.get('fecha_alta_reta', '')
        mes_inicio = 1
        if fecha_alta_str:
            try:
                alta = date.fromisoformat(fecha_alta_str)
                if alta.year == year:
                    mes_inicio = alta.month
                elif alta.year > year:
                    mes_inicio = 13
            except ValueError:
                pass

        meses = []
        total_pagado = 0.0
        for m in range(mes_inicio, 13):
            pago = pagos_map.get(m)
            pasado = (year < today.year) or (year == today.year and m <= today.month)
            importe = pago['importe'] if pago else 0.0
            total_pagado += importe
            meses.append({
                'num': m,
                'nombre': MESES_ES[m - 1],
                'pago': pago,
                'importe': importe,
                'pagado': bool(pago and pago['fecha_pago']),
                'pasado': pasado,
            })

        tarifa_plana_activa = config.get('reta_tarifa_plana', '0') == '1'

        return render_template('reta.html',
            cfg=config,
            year=year,
            years=years,
            meses=meses,
            total_pagado=round2(total_pagado),
            estimacion=estimacion,
            tramos=RETA_TRAMOS,
            tarifa_plana_activa=tarifa_plana_activa,
            tarifa_plana_importe=RETA_TARIFA_PLANA,
            meses_nombres=MESES_ES,
            today=today,
        )

    @app.route('/reta/pago', methods=['POST'], endpoint='reta_pago')
    def reta_pago():
        year  = int(request.form['year'])
        mes   = int(request.form['mes'])
        importe = float(request.form.get('importe') or 0)
        fecha_pago = request.form.get('fecha_pago') or None
        notas = request.form.get('notas', '')
        comprobante_path = None
        comprobante_nombre = None
        upload = request.files.get('comprobante_file')
        if upload and upload.filename:
            try:
                comprobante_path, comprobante_nombre = save_uploaded_file(
                    upload,
                    subdir='reta',
                    prefix=f'reta_{year}_{mes:02d}',
                    allowed_exts={'.pdf', '.png', '.jpg', '.jpeg'},
                    error_message='Solo se permiten PDF, PNG o JPG'
                )
            except ValueError as exc:
                flash(str(exc), 'danger')
        con = get_db()
        if comprobante_path:
            con.execute("""
                INSERT INTO pagos_reta (year, mes, importe, fecha_pago, notas, comprobante_path, comprobante_nombre)
                VALUES (?,?,?,?,?,?,?)
                ON CONFLICT(year, mes) DO UPDATE SET
                    importe=excluded.importe,
                    fecha_pago=excluded.fecha_pago,
                    notas=excluded.notas,
                    comprobante_path=excluded.comprobante_path,
                    comprobante_nombre=excluded.comprobante_nombre
            """, (year, mes, importe, fecha_pago, notas, comprobante_path, comprobante_nombre))
        else:
            con.execute("""
                INSERT INTO pagos_reta (year, mes, importe, fecha_pago, notas)
                VALUES (?,?,?,?,?)
                ON CONFLICT(year, mes) DO UPDATE SET
                    importe=excluded.importe,
                    fecha_pago=excluded.fecha_pago,
                    notas=excluded.notas
            """, (year, mes, importe, fecha_pago, notas))
        con.commit(); con.close()
        flash(f'Pago de {MESES_ES[mes-1]} guardado', 'success')
        return redirect(url_for('reta', year=year))

    @app.route('/reta/config', methods=['POST'], endpoint='reta_config')
    def reta_config():
        con = get_db()
        con.execute("INSERT OR REPLACE INTO config (key,value) VALUES ('fecha_alta_reta',?)",
                    (request.form.get('fecha_alta_reta',''),))
        con.execute("INSERT OR REPLACE INTO config (key,value) VALUES ('reta_tarifa_plana',?)",
                    ('1' if request.form.get('reta_tarifa_plana') else '0',))
        con.commit(); con.close()
        flash('Configuración RETA actualizada', 'success')
        return redirect(url_for('reta'))
