from flask import render_template, request, redirect, url_for, flash
from datetime import date

from extensions import get_db, cfg
from constants import CATEGORIAS, GASTO_ORIGENES
from services.expense_fiscal import gasto_tratamientos_por_origen
from services.numbering import next_recepcion_number


def register(app):
    @app.route('/gastos/plantillas', endpoint='gastos_plantillas')
    def gastos_plantillas():
        con = get_db()
        rows = con.execute(
            "SELECT p.*, prov.nombre as prov_nombre FROM plantillas_gasto p "
            "LEFT JOIN proveedores prov ON p.proveedor_id = prov.id ORDER BY p.concepto"
        ).fetchall()
        con.close()
        cat_map = dict(CATEGORIAS)
        return render_template('gastos_plantillas.html', cfg=cfg(), plantillas=rows, cat_map=cat_map)

    @app.route('/gastos/plantillas/nueva', methods=['GET', 'POST'], endpoint='plantilla_nueva')
    def plantilla_nueva():
        if request.method == 'POST':
            con = get_db()
            con.execute("""INSERT INTO plantillas_gasto
                (proveedor_id,proveedor,nif_proveedor,concepto,base_imponible,tipo_iva,
                 categoria,origen_fiscal,tratamiento_iva,deducible_irpf_pct,periodicidad,activa,notas)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                request.form.get('proveedor_id') or None,
                request.form['proveedor'],
                request.form.get('nif_proveedor',''),
                request.form['concepto'],
                float(request.form.get('base_imponible',0) or 0),
                float(request.form.get('tipo_iva',21) or 21),
                request.form.get('categoria','otros'),
                request.form.get('origen_fiscal','interior'),
                request.form.get('tratamiento_iva','interior_deducible'),
                float(request.form.get('deducible_irpf_pct',100) or 100),
                request.form.get('periodicidad','mensual'),
                1, request.form.get('notas',''),
            ))
            con.commit(); con.close()
            flash('Plantilla creada', 'success')
            return redirect(url_for('gastos_plantillas'))
        con = get_db()
        lista_proveedores = con.execute("SELECT id, nombre, nif, tipo FROM proveedores ORDER BY nombre").fetchall()
        con.close()
        return render_template('plantilla_form.html', cfg=cfg(), plantilla=None,
                               categorias=CATEGORIAS, gasto_origenes=GASTO_ORIGENES,
                               gasto_tratamientos=gasto_tratamientos_por_origen(),
                               lista_proveedores=lista_proveedores)

    @app.route('/gastos/plantillas/<int:tid>/editar', methods=['GET', 'POST'], endpoint='plantilla_editar')
    def plantilla_editar(tid):
        con = get_db()
        plantilla = con.execute("SELECT * FROM plantillas_gasto WHERE id=?", (tid,)).fetchone()
        if request.method == 'POST':
            con.execute("""UPDATE plantillas_gasto SET
                proveedor_id=?,proveedor=?,nif_proveedor=?,concepto=?,base_imponible=?,tipo_iva=?,
                categoria=?,origen_fiscal=?,tratamiento_iva=?,deducible_irpf_pct=?,periodicidad=?,activa=?,notas=?
                WHERE id=?""", (
                request.form.get('proveedor_id') or None,
                request.form['proveedor'],
                request.form.get('nif_proveedor',''),
                request.form['concepto'],
                float(request.form.get('base_imponible',0) or 0),
                float(request.form.get('tipo_iva',21) or 21),
                request.form.get('categoria','otros'),
                request.form.get('origen_fiscal','interior'),
                request.form.get('tratamiento_iva','interior_deducible'),
                float(request.form.get('deducible_irpf_pct',100) or 100),
                request.form.get('periodicidad','mensual'),
                int(request.form.get('activa','1')),
                request.form.get('notas',''), tid,
            ))
            con.commit(); con.close()
            flash('Plantilla actualizada', 'success')
            return redirect(url_for('gastos_plantillas'))
        lista_proveedores = con.execute("SELECT id, nombre, nif, tipo FROM proveedores ORDER BY nombre").fetchall()
        con.close()
        return render_template('plantilla_form.html', cfg=cfg(), plantilla=dict(plantilla),
                               categorias=CATEGORIAS, gasto_origenes=GASTO_ORIGENES,
                               gasto_tratamientos=gasto_tratamientos_por_origen(),
                               lista_proveedores=lista_proveedores)

    @app.route('/gastos/plantillas/<int:tid>/eliminar', methods=['POST'], endpoint='plantilla_eliminar')
    def plantilla_eliminar(tid):
        con = get_db()
        con.execute("DELETE FROM plantillas_gasto WHERE id=?", (tid,))
        con.commit(); con.close()
        flash('Plantilla eliminada', 'info')
        return redirect(url_for('gastos_plantillas'))

    @app.route('/gastos/plantillas/<int:tid>/crear-gasto', methods=['POST'], endpoint='plantilla_crear_gasto')
    def plantilla_crear_gasto(tid):
        con = get_db()
        p = con.execute("SELECT * FROM plantillas_gasto WHERE id=?", (tid,)).fetchone()
        if not p:
            con.close(); flash('Plantilla no encontrada', 'danger'); return redirect(url_for('gastos'))
        today = date.today()
        cuota_iva = round(p['base_imponible'] * p['tipo_iva'] / 100, 2)
        total = round(p['base_imponible'] + cuota_iva, 2)
        num_rec = next_recepcion_number(today.year)
        con.execute("""INSERT INTO gastos
            (numero_recepcion,plantilla_id,proveedor_id,proveedor,nif_proveedor,fecha,concepto,
             base_imponible,tipo_iva,cuota_iva,cuota_iva_deducible,total,
             categoria,origen_fiscal,tratamiento_iva,deducible_irpf_pct,estado,notas)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            num_rec, tid, p['proveedor_id'], p['proveedor'], p['nif_proveedor'],
            today.isoformat(), p['concepto'],
            p['base_imponible'], p['tipo_iva'], cuota_iva, cuota_iva, total,
            p['categoria'], p['origen_fiscal'], p['tratamiento_iva'], p['deducible_irpf_pct'],
            'pendiente', p['notas'] or '',
        ))
        con.commit(); con.close()
        flash(f'Gasto creado desde plantilla: {p["concepto"]}', 'success')
        return redirect(url_for('gastos'))
