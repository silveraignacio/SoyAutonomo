from flask import render_template, request, redirect, url_for, flash
from datetime import date

from extensions import get_db, cfg
from constants import CATEGORIAS_AMORT
from services.amortization import amortizacion_para_anno
from services.uploads import save_amort_attachment


def register(app):
    @app.route('/amortizaciones', endpoint='amortizaciones')
    def amortizaciones():
        year = int(request.args.get('year', date.today().year))
        con = get_db()
        assets = con.execute("SELECT * FROM amortizaciones ORDER BY fecha_compra").fetchall()
        con.close()
        tabla = []
        for a in assets:
            a = dict(a)
            vida = max(int(a['vida_util_anos'] or 1), 1)
            cuota = float(a['cuota_anual_override'] or 0) or float(a['valor_compra'] or 0) / vida
            try:
                compra = date.fromisoformat(a['fecha_compra'])
            except (ValueError, TypeError):
                compra = None
            anno_fin = (compra.year + vida - 1) if compra else None
            pendiente = max(0.0, float(a['valor_compra'] or 0) - sum(
                amortizacion_para_anno(a, y) for y in range(compra.year if compra else year, year)
            )) if compra else 0.0
            tabla.append({**a, 'cuota_anual_calc': round(cuota, 2),
                          'anno_fin': anno_fin, 'cuota_year': amortizacion_para_anno(a, year),
                          'pendiente_inicio_year': round(pendiente, 2)})
        total_year = sum(r['cuota_year'] for r in tabla)
        years = list(range(max(date.today().year - 3, 2020), date.today().year + 2))
        return render_template('amortizaciones.html', cfg=cfg(), tabla=tabla,
                               year=year, years=years, total_year=total_year,
                               categorias=dict(CATEGORIAS_AMORT))

    @app.route('/amortizaciones/nuevo', methods=['GET', 'POST'], endpoint='amortizacion_nueva')
    def amortizacion_nueva():
        if request.method == 'POST':
            adj_path, adj_nombre = save_amort_attachment(request.files.get('adjunto'))
            con = get_db()
            con.execute("""INSERT INTO amortizaciones
                (descripcion, categoria, fecha_compra, valor_compra, vida_util_anos, cuota_anual_override, notas, adjunto_path, adjunto_nombre)
                VALUES (?,?,?,?,?,?,?,?,?)""", (
                request.form['descripcion'],
                request.form.get('categoria', 'otros'),
                request.form['fecha_compra'],
                float(request.form.get('valor_compra', 0) or 0),
                int(request.form.get('vida_util_anos', 5) or 5),
                float(request.form.get('cuota_anual_override') or 0) or None,
                request.form.get('notas', ''),
                adj_path, adj_nombre,
            ))
            con.commit(); con.close()
            flash('Bien de inversión registrado', 'success')
            return redirect(url_for('amortizaciones'))
        return render_template('amortizacion_form.html', cfg=cfg(), asset=None,
                               categorias=CATEGORIAS_AMORT, today=date.today().isoformat())

    @app.route('/amortizaciones/<int:aid>/editar', methods=['GET', 'POST'], endpoint='amortizacion_editar')
    def amortizacion_editar(aid):
        con = get_db()
        asset = con.execute("SELECT * FROM amortizaciones WHERE id=?", (aid,)).fetchone()
        if not asset:
            con.close(); flash('No encontrado', 'danger'); return redirect(url_for('amortizaciones'))
        if request.method == 'POST':
            adj_path, adj_nombre = save_amort_attachment(request.files.get('adjunto'))
            if adj_path is None:
                adj_path = asset['adjunto_path']
                adj_nombre = asset['adjunto_nombre']
            con.execute("""UPDATE amortizaciones SET descripcion=?,categoria=?,fecha_compra=?,
                valor_compra=?,vida_util_anos=?,cuota_anual_override=?,notas=?,adjunto_path=?,adjunto_nombre=? WHERE id=?""", (
                request.form['descripcion'],
                request.form.get('categoria', 'otros'),
                request.form['fecha_compra'],
                float(request.form.get('valor_compra', 0) or 0),
                int(request.form.get('vida_util_anos', 5) or 5),
                float(request.form.get('cuota_anual_override') or 0) or None,
                request.form.get('notas', ''),
                adj_path, adj_nombre, aid,
            ))
            con.commit(); con.close()
            flash('Bien de inversión actualizado', 'success')
            return redirect(url_for('amortizaciones'))
        con.close()
        return render_template('amortizacion_form.html', cfg=cfg(), asset=dict(asset),
                               categorias=CATEGORIAS_AMORT, today=date.today().isoformat())

    @app.route('/amortizaciones/<int:aid>/eliminar', methods=['POST'], endpoint='amortizacion_eliminar')
    def amortizacion_eliminar(aid):
        con = get_db()
        con.execute("DELETE FROM amortizaciones WHERE id=?", (aid,))
        con.commit(); con.close()
        flash('Bien de inversión eliminado', 'info')
        return redirect(url_for('amortizaciones'))
