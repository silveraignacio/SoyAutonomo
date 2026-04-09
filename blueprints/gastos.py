from flask import render_template, request, redirect, url_for, flash
from datetime import date

from extensions import get_db, cfg
from constants import CATEGORIAS, GASTO_ORIGENES
from services.uploads import save_gasto_attachment
from services.expense_fiscal import normalize_gasto_fiscal_fields, gasto_tratamientos_por_origen
from services.numbering import next_recepcion_number


def _plantillas_pendientes(con, today):
    """Devuelve plantillas activas que aún no tienen un gasto creado en el período actual."""
    plantillas = con.execute(
        "SELECT p.*, prov.nombre as prov_nombre FROM plantillas_gasto p "
        "LEFT JOIN proveedores prov ON p.proveedor_id = prov.id WHERE p.activa=1"
    ).fetchall()
    pendientes = []
    ym = today.strftime('%Y-%m')
    yq_start = {1:'01', 2:'04', 3:'07', 4:'10'}[(today.month - 1) // 3 + 1]
    yq_end = {1:'03', 2:'06', 3:'09', 4:'12'}[(today.month - 1) // 3 + 1]
    for p in plantillas:
        if p['periodicidad'] == 'mensual':
            usado = con.execute(
                "SELECT id FROM gastos WHERE plantilla_id=? AND strftime('%Y-%m',fecha)=?",
                (p['id'], ym)
            ).fetchone()
        elif p['periodicidad'] == 'trimestral':
            usado = con.execute(
                "SELECT id FROM gastos WHERE plantilla_id=? AND strftime('%Y',fecha)=? "
                "AND strftime('%m',fecha) BETWEEN ? AND ?",
                (p['id'], str(today.year), yq_start, yq_end)
            ).fetchone()
        else:  # anual
            usado = con.execute(
                "SELECT id FROM gastos WHERE plantilla_id=? AND strftime('%Y',fecha)=?",
                (p['id'], str(today.year))
            ).fetchone()
        if not usado:
            pendientes.append(dict(p))
    return pendientes


def register(app):
    @app.route('/gastos', endpoint='gastos')
    def gastos():
        con = get_db()
        year = request.args.get('year', date.today().year)
        rows = con.execute(
            "SELECT * FROM gastos WHERE strftime('%Y',fecha)=? ORDER BY fecha DESC", (str(year),)
        ).fetchall()
        years = con.execute("SELECT DISTINCT strftime('%Y',fecha) as y FROM gastos ORDER BY y DESC").fetchall()
        plantillas_pendientes = _plantillas_pendientes(con, date.today()) if int(year) == date.today().year else []
        con.close()
        cat_map = dict(CATEGORIAS)
        return render_template('gastos.html', cfg=cfg(), gastos=rows,
                               categorias=cat_map, selected_year=int(year),
                               years=[r['y'] for r in years if r['y']],
                               plantillas_pendientes=plantillas_pendientes)

    @app.route('/gastos/nuevo', methods=['GET', 'POST'], endpoint='gasto_nuevo')
    def gasto_nuevo():
        if request.method == 'POST':
            try:
                fiscal = normalize_gasto_fiscal_fields(request.form)
                proveedor_id = request.form.get('proveedor_id') or None
                num_rec = next_recepcion_number(date.today().year)
                adj_path, adj_nombre = save_gasto_attachment(request.files.get('adjunto'))
                con = get_db()
                con.execute("""INSERT INTO gastos
                    (numero_recepcion,proveedor_id,numero_factura,fecha,proveedor,nif_proveedor,concepto,base_imponible,
                     tipo_iva,cuota_iva,cuota_iva_deducible,total,categoria,origen_fiscal,tratamiento_iva,deducible_irpf_pct,
                     es_bien_inversion,estado,fecha_pago,notas,adjunto_path,adjunto_nombre)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (num_rec, proveedor_id,
                     request.form.get('numero_factura',''), request.form['fecha'],
                     request.form['proveedor'], request.form.get('nif_proveedor',''),
                     request.form['concepto'], fiscal['base_imponible'], fiscal['tipo_iva'], fiscal['cuota_iva'],
                     fiscal['cuota_iva_deducible'], fiscal['total'], fiscal['categoria'], fiscal['origen_fiscal'],
                     fiscal['tratamiento_iva'], fiscal['deducible_irpf_pct'],
                     int(request.form.get('es_bien_inversion','0')),
                     request.form.get('estado','pendiente'),
                     request.form.get('fecha_pago') or None,
                     request.form.get('notas',''), adj_path, adj_nombre))
                con.commit(); con.close()
                flash('Gasto registrado', 'success')
                return redirect(url_for('gastos'))
            except ValueError as exc:
                flash(str(exc), 'danger')
        con = get_db()
        lista_proveedores = con.execute("SELECT id, nombre, nif, tipo FROM proveedores ORDER BY nombre").fetchall()
        con.close()
        return render_template('gasto_form.html', cfg=cfg(), gasto=None,
                               categorias=CATEGORIAS, today=date.today().isoformat(),
                               gasto_origenes=GASTO_ORIGENES, gasto_tratamientos=gasto_tratamientos_por_origen(),
                               lista_proveedores=lista_proveedores)

    @app.route('/gastos/<int:gid>/editar', methods=['GET', 'POST'], endpoint='gasto_editar')
    def gasto_editar(gid):
        con = get_db()
        gasto = con.execute("SELECT * FROM gastos WHERE id=?", (gid,)).fetchone()
        if request.method == 'POST':
            try:
                fiscal = normalize_gasto_fiscal_fields(request.form)
                proveedor_id = request.form.get('proveedor_id') or None
                adj_path, adj_nombre = save_gasto_attachment(request.files.get('adjunto'))
                if adj_path is None:
                    adj_path = gasto['adjunto_path']
                    adj_nombre = gasto['adjunto_nombre']
                con.execute("""UPDATE gastos SET
                    proveedor_id=?,numero_factura=?,fecha=?,proveedor=?,nif_proveedor=?,concepto=?,base_imponible=?,
                    tipo_iva=?,cuota_iva=?,cuota_iva_deducible=?,total=?,categoria=?,origen_fiscal=?,tratamiento_iva=?,deducible_irpf_pct=?,
                    es_bien_inversion=?,estado=?,fecha_pago=?,notas=?,adjunto_path=?,adjunto_nombre=? WHERE id=?""",
                    (proveedor_id,
                     request.form.get('numero_factura',''), request.form['fecha'],
                     request.form['proveedor'], request.form.get('nif_proveedor',''),
                     request.form['concepto'], fiscal['base_imponible'], fiscal['tipo_iva'], fiscal['cuota_iva'],
                     fiscal['cuota_iva_deducible'], fiscal['total'], fiscal['categoria'], fiscal['origen_fiscal'],
                     fiscal['tratamiento_iva'], fiscal['deducible_irpf_pct'],
                     int(request.form.get('es_bien_inversion','0')),
                     request.form.get('estado','pendiente'),
                     request.form.get('fecha_pago') or None,
                     request.form.get('notas',''), adj_path, adj_nombre, gid))
                con.commit(); con.close()
                flash('Gasto actualizado', 'success')
                return redirect(url_for('gastos'))
            except ValueError as exc:
                flash(str(exc), 'danger')
        lista_proveedores = con.execute("SELECT id, nombre, nif, tipo FROM proveedores ORDER BY nombre").fetchall()
        con.close()
        return render_template('gasto_form.html', cfg=cfg(), gasto=gasto,
                               categorias=CATEGORIAS, today=date.today().isoformat(),
                               gasto_origenes=GASTO_ORIGENES, gasto_tratamientos=gasto_tratamientos_por_origen(),
                               lista_proveedores=lista_proveedores)

    @app.route('/gastos/<int:gid>/eliminar', methods=['POST'], endpoint='gasto_eliminar')
    def gasto_eliminar(gid):
        con = get_db()
        con.execute("DELETE FROM gastos WHERE id=?", (gid,))
        con.commit(); con.close()
        flash('Gasto eliminado', 'warning')
        return redirect(url_for('gastos'))
