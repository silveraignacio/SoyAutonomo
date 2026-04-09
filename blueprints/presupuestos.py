import sqlite3
from flask import render_template, request, redirect, url_for, flash, send_file
from datetime import date

from extensions import get_db, cfg
from constants import PRESUPUESTO_ESTADOS
from utils import to_float
from services.numbering import next_invoice_number, next_presupuesto_number, get_presupuesto_lineas, save_presupuesto_lineas
from services.invoice_lines import parse_invoice_lines, totals_from_invoice_lines
from services.invoice_fiscal import missing_invoice_config_fields, default_invoice_classification


def register(app):
    @app.route('/presupuestos', endpoint='presupuestos')
    def presupuestos():
        con = get_db()
        year = request.args.get('year', date.today().year)
        estado_filter = request.args.get('estado', '')
        q = "SELECT p.*, c.nombre as cliente_nombre FROM presupuestos p LEFT JOIN clientes c ON p.cliente_id=c.id WHERE strftime('%Y',p.fecha)=?"
        params = [str(year)]
        if estado_filter:
            q += " AND p.estado=?"
            params.append(estado_filter)
        q += " ORDER BY p.fecha DESC, p.id DESC"
        rows = [dict(r) for r in con.execute(q, params).fetchall()]
        years_rows = con.execute("SELECT DISTINCT strftime('%Y',fecha) as y FROM presupuestos ORDER BY y DESC").fetchall()
        years = sorted({r['y'] for r in years_rows if r['y']} | {str(date.today().year)}, reverse=True)
        con.close()
        return render_template('presupuestos.html',
            presupuestos=rows, year=int(year), years=years,
            estado_filter=estado_filter, estados=PRESUPUESTO_ESTADOS,
            cfg=cfg(), today=date.today())

    @app.route('/presupuestos/nuevo', methods=['GET', 'POST'], endpoint='presupuesto_nuevo')
    def presupuesto_nuevo():
        con = get_db()
        config = cfg()
        clientes = con.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
        lineas = [{'orden':1,'descripcion':'','cantidad':1,'precio_unitario':0,'base_imponible':0,'tipo_iva':21,'cuota_iva':0,'total':0}]
        if request.method == 'POST':
            tipo_op = request.form.get('tipo_operacion', 'nacional')
            tipo_irpf = to_float(request.form.get('tipo_irpf', config.get('irpf_tipo', 0)), 0)
            numero = request.form.get('numero') or next_presupuesto_number()
            cliente_id = request.form.get('cliente_id') or None
            try:
                lineas = parse_invoice_lines(request.form, tipo_op=tipo_op, config=config)
                totals = totals_from_invoice_lines(lineas, tipo_op=tipo_op, tipo_irpf=tipo_irpf)
                con.execute("""INSERT INTO presupuestos
                    (numero, fecha, fecha_validez, cliente_id, concepto, base_imponible,
                     tipo_iva, cuota_iva, tipo_irpf, cuota_irpf, total, tipo_operacion,
                     condiciones, notas, estado)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (numero, request.form['fecha'],
                     request.form.get('fecha_validez') or None,
                     cliente_id, totals['concepto'], totals['base_imponible'],
                     totals['tipo_iva'], totals['cuota_iva'], totals['tipo_irpf'],
                     totals['cuota_irpf'], totals['total'], tipo_op,
                     request.form.get('condiciones', ''),
                     request.form.get('notas', ''), 'borrador'))
                pid = con.execute("SELECT last_insert_rowid()").fetchone()[0]
                save_presupuesto_lineas(con, pid, lineas)
                con.commit()
                con.close()
                flash(f'Presupuesto {numero} creado', 'success')
                return redirect(url_for('presupuesto_detalle', pid=pid))
            except ValueError as exc:
                flash(str(exc), 'danger')
            except sqlite3.IntegrityError:
                flash(f'El número {numero} ya existe', 'danger')
        next_num = next_presupuesto_number()
        con.close()
        return render_template('presupuesto_form.html',
            cfg=config, clientes=clientes, presupuesto=None, lineas=lineas,
            next_num=next_num, today=date.today().isoformat(),
            emisor_missing_fields=missing_invoice_config_fields(config))

    @app.route('/presupuestos/<int:pid>', endpoint='presupuesto_detalle')
    def presupuesto_detalle(pid):
        con = get_db()
        p = con.execute(
            "SELECT p.*, c.nombre as cliente_nombre, c.nif as cliente_nif, c.direccion as c_dir, "
            "c.cp as c_cp, c.ciudad as c_ciudad, c.pais as c_pais "
            "FROM presupuestos p LEFT JOIN clientes c ON p.cliente_id=c.id WHERE p.id=?", (pid,)
        ).fetchone()
        if not p:
            con.close()
            flash('Presupuesto no encontrado', 'danger')
            return redirect(url_for('presupuestos'))
        lineas = get_presupuesto_lineas(con, pid)
        con.close()
        return render_template('presupuesto_detalle.html',
            p=dict(p), lineas=lineas, estados=PRESUPUESTO_ESTADOS, cfg=cfg())

    @app.route('/presupuestos/<int:pid>/editar', methods=['GET', 'POST'], endpoint='presupuesto_editar')
    def presupuesto_editar(pid):
        con = get_db()
        config = cfg()
        p = con.execute("SELECT * FROM presupuestos WHERE id=?", (pid,)).fetchone()
        if not p:
            con.close()
            flash('Presupuesto no encontrado', 'danger')
            return redirect(url_for('presupuestos'))
        clientes = con.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
        if request.method == 'POST':
            tipo_op = request.form.get('tipo_operacion', 'nacional')
            tipo_irpf = to_float(request.form.get('tipo_irpf', config.get('irpf_tipo', 0)), 0)
            numero = request.form.get('numero') or p['numero']
            cliente_id = request.form.get('cliente_id') or None
            try:
                lineas = parse_invoice_lines(request.form, tipo_op=tipo_op, config=config)
                totals = totals_from_invoice_lines(lineas, tipo_op=tipo_op, tipo_irpf=tipo_irpf)
                con.execute("""UPDATE presupuestos SET
                    numero=?, fecha=?, fecha_validez=?, cliente_id=?, concepto=?,
                    base_imponible=?, tipo_iva=?, cuota_iva=?, tipo_irpf=?, cuota_irpf=?,
                    total=?, tipo_operacion=?, condiciones=?, notas=?
                    WHERE id=?""",
                    (numero, request.form['fecha'],
                     request.form.get('fecha_validez') or None,
                     cliente_id, totals['concepto'], totals['base_imponible'],
                     totals['tipo_iva'], totals['cuota_iva'], totals['tipo_irpf'],
                     totals['cuota_irpf'], totals['total'], tipo_op,
                     request.form.get('condiciones', ''),
                     request.form.get('notas', ''), pid))
                save_presupuesto_lineas(con, pid, lineas)
                con.commit()
                con.close()
                flash('Presupuesto actualizado', 'success')
                return redirect(url_for('presupuesto_detalle', pid=pid))
            except ValueError as exc:
                flash(str(exc), 'danger')
            except sqlite3.IntegrityError:
                flash(f'El número {numero} ya existe', 'danger')
        lineas = get_presupuesto_lineas(con, pid)
        con.close()
        return render_template('presupuesto_form.html',
            cfg=config, clientes=clientes, presupuesto=dict(p), lineas=lineas,
            next_num=p['numero'], today=date.today().isoformat(),
            emisor_missing_fields=missing_invoice_config_fields(config))

    @app.route('/presupuestos/<int:pid>/estado', methods=['POST'], endpoint='presupuesto_estado')
    def presupuesto_estado(pid):
        nuevo_estado = request.form.get('estado', '')
        if nuevo_estado not in PRESUPUESTO_ESTADOS:
            flash('Estado no válido', 'danger')
            return redirect(url_for('presupuesto_detalle', pid=pid))
        con = get_db()
        p = con.execute("SELECT estado FROM presupuestos WHERE id=?", (pid,)).fetchone()
        if not p:
            con.close()
            flash('Presupuesto no encontrado', 'danger')
            return redirect(url_for('presupuestos'))
        if p['estado'] == 'facturado':
            con.close()
            flash('No se puede cambiar el estado de un presupuesto ya facturado', 'danger')
            return redirect(url_for('presupuesto_detalle', pid=pid))
        con.execute("UPDATE presupuestos SET estado=? WHERE id=?", (nuevo_estado, pid))
        con.commit()
        con.close()
        flash(f'Estado cambiado a {PRESUPUESTO_ESTADOS[nuevo_estado][0]}', 'success')
        return redirect(url_for('presupuesto_detalle', pid=pid))

    @app.route('/presupuestos/<int:pid>/eliminar', methods=['POST'], endpoint='presupuesto_eliminar')
    def presupuesto_eliminar(pid):
        con = get_db()
        p = con.execute("SELECT numero, estado FROM presupuestos WHERE id=?", (pid,)).fetchone()
        if p and p['estado'] == 'facturado':
            con.close()
            flash('No se puede eliminar un presupuesto ya facturado', 'danger')
            return redirect(url_for('presupuesto_detalle', pid=pid))
        con.execute("DELETE FROM presupuestos WHERE id=?", (pid,))
        con.commit()
        con.close()
        flash(f'Presupuesto {p["numero"] if p else ""} eliminado', 'success')
        return redirect(url_for('presupuestos'))

    @app.route('/presupuestos/<int:pid>/pdf', endpoint='presupuesto_pdf')
    def presupuesto_pdf(pid):
        from pdf_gen import generar_pdf_presupuesto
        con = get_db()
        p = con.execute(
            "SELECT p.*, c.nombre as c_nombre, c.nif as c_nif, c.direccion as c_dir, "
            "c.cp as c_cp, c.ciudad as c_ciudad, c.pais as c_pais "
            "FROM presupuestos p LEFT JOIN clientes c ON p.cliente_id=c.id WHERE p.id=?", (pid,)
        ).fetchone()
        if not p:
            con.close()
            flash('Presupuesto no encontrado', 'danger')
            return redirect(url_for('presupuestos'))
        p_data = dict(p)
        p_data['lineas'] = get_presupuesto_lineas(con, pid)
        con.close()
        buf = generar_pdf_presupuesto(p_data, cfg())
        return send_file(buf, mimetype='application/pdf',
                         download_name=f"presupuesto_{p['numero']}.pdf", as_attachment=True)

    @app.route('/presupuestos/<int:pid>/convertir', methods=['POST'], endpoint='presupuesto_convertir')
    def presupuesto_convertir(pid):
        con = get_db()
        config = cfg()
        p = con.execute("SELECT * FROM presupuestos WHERE id=?", (pid,)).fetchone()
        if not p:
            con.close()
            flash('Presupuesto no encontrado', 'danger')
            return redirect(url_for('presupuestos'))
        if p['estado'] == 'facturado':
            con.close()
            flash('Este presupuesto ya fue convertido en factura', 'danger')
            return redirect(url_for('presupuesto_detalle', pid=pid))
        lineas = get_presupuesto_lineas(con, pid)
        numero = next_invoice_number('F')
        try:
            con.execute("""INSERT INTO facturas
                (numero, serie, fecha, cliente_id, concepto, base_imponible,
                 tipo_iva, cuota_iva, tipo_irpf, cuota_irpf, total,
                 tipo_operacion, clasificacion_fiscal, estado, notas)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (numero, 'F', date.today().isoformat(), p['cliente_id'], p['concepto'],
                 p['base_imponible'], p['tipo_iva'], p['cuota_iva'],
                 p['tipo_irpf'], p['cuota_irpf'], p['total'],
                 p['tipo_operacion'],
                 default_invoice_classification(p['tipo_operacion']),
                 'emitida', p['notas'] or ''))
            fid = con.execute("SELECT last_insert_rowid()").fetchone()[0]
            for linea in lineas:
                con.execute("""INSERT INTO factura_lineas
                    (factura_id, orden, descripcion, cantidad, precio_unitario,
                     base_imponible, tipo_iva, cuota_iva, tipo_irpf, cuota_irpf, total)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (fid, linea['orden'], linea['descripcion'], linea['cantidad'],
                     linea['precio_unitario'], linea['base_imponible'], linea['tipo_iva'],
                     linea['cuota_iva'], 0, 0, linea['total']))
            con.execute("UPDATE presupuestos SET estado='facturado', factura_id=? WHERE id=?", (fid, pid))
            con.commit()
            con.close()
            flash(f'Presupuesto convertido a factura {numero}', 'success')
            return redirect(url_for('factura_editar', fid=fid))
        except sqlite3.IntegrityError:
            con.rollback()
            con.close()
            flash('Error al crear la factura. Inténtalo de nuevo.', 'danger')
            return redirect(url_for('presupuesto_detalle', pid=pid))
