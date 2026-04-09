import io
import csv
from flask import render_template, request, redirect, url_for, flash, send_file
from datetime import date

from extensions import get_db, cfg
from utils import round2, to_float, clean_text
from services.invoice_lines import get_factura_lineas_map, totals_from_invoice_lines
from services.fiscal_reports import get_trimestre_data, get_annual_fiscal_data


def register(app):
    @app.route('/informes', endpoint='informes')
    def informes():
        year = int(request.args.get('year', date.today().year))
        trimestre = int(request.args.get('trimestre', (date.today().month - 1) // 3 + 1))
        data = get_trimestre_data(year, trimestre)
        annual = get_annual_fiscal_data(year)
        years = list(range(date.today().year, date.today().year - 5, -1))
        return render_template('informes.html', cfg=cfg(), data=data,
                               annual=annual, years=years, selected_year=year, selected_t=trimestre)

    @app.route('/informes/pagos-irpf', methods=['POST'], endpoint='informes_pagos_irpf')
    def informes_pagos_irpf():
        year = int(request.form['year'])
        trimestre_actual = int(request.form['trimestre_actual'])
        con = get_db()
        for prev_q in range(1, trimestre_actual):
            importe = round2(to_float(request.form.get(f'importe_t{prev_q}'), 0))
            notas = clean_text(request.form.get(f'notas_t{prev_q}'))
            con.execute("""
                INSERT INTO pagos_fraccionados_irpf (year, trimestre, importe, notas)
                VALUES (?,?,?,?)
                ON CONFLICT(year, trimestre) DO UPDATE SET
                    importe=excluded.importe,
                    notas=excluded.notas
            """, (year, prev_q, importe, notas))
        con.commit()
        con.close()
        flash('Importes de referencia para la casilla 05 del Modelo 130 guardados', 'success')
        return redirect(url_for('informes', year=year, trimestre=trimestre_actual))

    @app.route('/informes/ajustes-130', methods=['POST'], endpoint='informes_ajustes_130')
    def informes_ajustes_130():
        year = int(request.form['year'])
        trimestre = int(request.form['trimestre'])
        con = get_db()
        con.execute("""
            INSERT INTO ajustes_modelo_130
            (year, trimestre, minoracion_c13, negativos_previos_c15, deduccion_vivienda_c16, complementaria_c18, notas)
            VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(year, trimestre) DO UPDATE SET
                minoracion_c13=excluded.minoracion_c13,
                negativos_previos_c15=excluded.negativos_previos_c15,
                deduccion_vivienda_c16=excluded.deduccion_vivienda_c16,
                complementaria_c18=excluded.complementaria_c18,
                notas=excluded.notas
        """, (
            year,
            trimestre,
            round2(to_float(request.form.get('minoracion_c13'), 0)),
            round2(to_float(request.form.get('negativos_previos_c15'), 0)),
            round2(to_float(request.form.get('deduccion_vivienda_c16'), 0)),
            round2(to_float(request.form.get('complementaria_c18'), 0)),
            clean_text(request.form.get('notas')),
        ))
        con.commit()
        con.close()
        flash('Ajustes del Modelo 130 guardados', 'success')
        return redirect(url_for('informes', year=year, trimestre=trimestre))

    @app.route('/informes/excel', endpoint='informe_excel')
    def informe_excel():
        from excel_gen import generar_excel
        year = int(request.args.get('year', date.today().year))
        trimestre = int(request.args.get('trimestre', (date.today().month - 1) // 3 + 1))
        modelo = request.args.get('modelo', None)
        data = get_trimestre_data(year, trimestre)
        data['annual'] = get_annual_fiscal_data(year)
        buf = generar_excel(data, cfg(), solo_modelo=modelo)
        if modelo in ('390', 'irpf'):
            fname = f"modelo_{modelo}_{year}.xlsx"
        elif modelo:
            fname = f"modelo_{modelo}_{year}_T{trimestre}.xlsx"
        else:
            fname = f"informe_fiscal_{year}_T{trimestre}.xlsx"
        return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         download_name=fname, as_attachment=True)

    @app.route('/informes/csv', endpoint='informe_csv')
    def informe_csv():
        year = int(request.args.get('year', date.today().year))
        tipo = request.args.get('tipo', 'facturas')
        con = get_db()
        buf = io.StringIO()
        if tipo == 'facturas':
            rows = con.execute("SELECT f.*, c.nombre as cliente FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id WHERE strftime('%Y',f.fecha)=? ORDER BY f.numero", (str(year),)).fetchall()
            lineas_map = get_factura_lineas_map(con, rows)
            w = csv.writer(buf)
            w.writerow(['Número','Fecha','Cliente','Concepto','Base','IVA%','Cuota IVA','IRPF%','Cuota IRPF','Total','Tipo op.','Estado'])
            for r in rows:
                resumen = totals_from_invoice_lines(lineas_map.get(r['id'], []), r['tipo_operacion'], r['tipo_irpf'])
                w.writerow([r['numero'],r['fecha'],r['cliente'],r['concepto'],r['base_imponible'],resumen['iva_resumen'],r['cuota_iva'],resumen['irpf_resumen'],r['cuota_irpf'],r['total'],r['tipo_operacion'],r['estado']])
        else:
            rows = con.execute("SELECT * FROM gastos WHERE strftime('%Y',fecha)=? ORDER BY fecha", (str(year),)).fetchall()
            w = csv.writer(buf)
            w.writerow(['Nº Recepción','Nº Factura Prov.','Fecha','Proveedor','NIF','Concepto','Base','IVA%','Cuota IVA','IVA Deducible','Total','Categoría','Deducible IRPF%'])
            for r in rows:
                w.writerow([r['numero_recepcion'] or '',r['numero_factura'],r['fecha'],r['proveedor'],r['nif_proveedor'],r['concepto'],r['base_imponible'],r['tipo_iva'],r['cuota_iva'],r['cuota_iva_deducible'],r['total'],r['categoria'],r['deducible_irpf_pct']])
        con.close()
        buf.seek(0)
        return send_file(io.BytesIO(buf.getvalue().encode('utf-8-sig')),
                         mimetype='text/csv', download_name=f'{tipo}_{year}.csv', as_attachment=True)
