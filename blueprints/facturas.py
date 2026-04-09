import sqlite3
from flask import render_template, request, redirect, url_for, flash, send_file
from datetime import date

from extensions import get_db, cfg
from constants import FACTURA_CLASIFICACIONES
from utils import to_float, clean_text, round2
from services.numbering import _auto_vencimiento, next_invoice_number
from services.invoice_lines import (
    default_invoice_line, extract_invoice_line_drafts, parse_invoice_lines,
    totals_from_invoice_lines, get_factura_lineas, get_factura_lineas_map, save_factura_lineas,
)
from services.invoice_fiscal import (
    missing_invoice_config_fields, default_invoice_classification,
    validate_invoice_fiscal_classification, validate_invoice_context, parse_rectificativa_fields,
)
from services.payments import (
    get_cobros_map, get_rectificativas_count_map,
    enrich_facturas_with_rectification_data, enrich_facturas_with_payment_data,
    refresh_factura_payment_status,
)
from services.uploads import save_cobro_attachment


def register(app):
    def cobro_return_redirect(fid):
        return_to = request.form.get('return_to', 'editar')
        if return_to == 'detalle':
            return redirect(url_for('factura_detalle', fid=fid))
        return redirect(url_for('factura_editar', fid=fid))

    @app.route('/facturas', endpoint='facturas')
    def facturas():
        con = get_db()
        year = request.args.get('year', date.today().year)
        rows = con.execute("""
            SELECT f.*, c.nombre as cliente_nombre
            FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id
            WHERE strftime('%Y',f.fecha)=?
            ORDER BY f.numero DESC
        """, (str(year),)).fetchall()
        years = con.execute("SELECT DISTINCT strftime('%Y',fecha) as y FROM facturas ORDER BY y DESC").fetchall()
        lineas_map = get_factura_lineas_map(con, rows)
        facturas_data = enrich_facturas_with_rectification_data(con, enrich_facturas_with_payment_data(con, rows))
        facturas_by_id = {f['id']: f for f in facturas_data}
        for row in rows:
            factura = facturas_by_id[row['id']]
            lineas = lineas_map.get(factura['id'], [])
            resumen = totals_from_invoice_lines(lineas, factura['tipo_operacion'], factura['tipo_irpf']) if lineas else {}
            factura['lineas_count'] = len(lineas)
            factura['iva_resumen'] = resumen.get('iva_resumen', '—')
            factura['irpf_resumen'] = resumen.get('irpf_resumen', '—')
        con.close()
        return render_template('facturas.html', cfg=cfg(), facturas=facturas_data,
                               selected_year=int(year), years=[r['y'] for r in years if r['y']])

    @app.route('/facturas/nueva', methods=['GET', 'POST'], endpoint='factura_nueva')
    def factura_nueva():
        con = get_db()
        clientes = con.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
        config = cfg()
        lineas = [default_invoice_line(config)]
        rectificativa_origen = None
        if request.method == 'POST':
            tipo_op = request.form.get('tipo_operacion', 'nacional')
            clasificacion_fiscal = request.form.get('clasificacion_fiscal') or default_invoice_classification(tipo_op)
            tipo_irpf = to_float(request.form.get('tipo_irpf', config.get('irpf_tipo', 0)), 0)
            lineas = extract_invoice_line_drafts(request.form, tipo_op=tipo_op, config=config, clasificacion=clasificacion_fiscal)
            serie = request.form.get('serie') or config.get('serie_defecto', 'F')
            numero = request.form.get('numero') or next_invoice_number(serie)
            factura_rectificada_id = request.form.get('factura_rectificada_id') or None
            motivo_rectificacion = (request.form.get('motivo_rectificacion') or '').strip()
            try:
                cliente_id = request.form.get('cliente_id') or None
                cliente = con.execute("SELECT * FROM clientes WHERE id=?", (cliente_id,)).fetchone() if cliente_id else None
                validate_invoice_context(config, dict(cliente) if cliente else None, tipo_op)
                tipo_rectificativa, metodo_rectificacion = parse_rectificativa_fields(request.form)
                if serie == 'R':
                    if not factura_rectificada_id:
                        raise ValueError('Las facturas rectificativas deben crearse desde una factura anulada.')
                    rectificativa_origen = con.execute("SELECT id, numero, estado FROM facturas WHERE id=?", (factura_rectificada_id,)).fetchone()
                    if not rectificativa_origen or rectificativa_origen['estado'] != 'anulada':
                        raise ValueError('Solo puedes crear una rectificativa a partir de una factura anulada.')
                    if get_rectificativas_count_map(con, [rectificativa_origen['id']]).get(rectificativa_origen['id'], 0) > 0:
                        raise ValueError(f"La factura {rectificativa_origen['numero']} ya tiene una rectificativa asociada.")
                    if not motivo_rectificacion:
                        raise ValueError('Indica el motivo de la rectificación.')
                else:
                    tipo_rectificativa, metodo_rectificacion = '', ''
                lineas = parse_invoice_lines(request.form, tipo_op=tipo_op, config=config, allow_negative=(serie == 'R'), clasificacion=clasificacion_fiscal)
                validate_invoice_fiscal_classification(tipo_op, clasificacion_fiscal, lineas)
                if clasificacion_fiscal in {'servicio_ue_b2b', 'entrega_intracom'}:
                    cliente_dict = dict(cliente) if cliente else {}
                    if not clean_text(cliente_dict.get('nif_iva')):
                        raise ValueError('Para aplicar la exención B2B UE, registra el NIF-IVA intracomunitario del cliente.')
                totals = totals_from_invoice_lines(lineas, tipo_op=tipo_op, tipo_irpf=tipo_irpf)
                con.execute("""INSERT INTO facturas
                    (numero,serie,fecha,fecha_vencimiento,fecha_operacion,cliente_id,factura_rectificada_id,motivo_rectificacion,tipo_rectificativa,metodo_rectificacion,concepto,base_imponible,
                     tipo_iva,cuota_iva,tipo_irpf,cuota_irpf,total,tipo_operacion,clasificacion_fiscal,estado,notas)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (numero, serie, request.form['fecha'],
                     request.form.get('fecha_vencimiento') or _auto_vencimiento(request.form['fecha'], config),
                     request.form.get('fecha_operacion') or None,
                     cliente_id, factura_rectificada_id, motivo_rectificacion, tipo_rectificativa, metodo_rectificacion,
                     totals['concepto'], totals['base_imponible'], totals['tipo_iva'], totals['cuota_iva'],
                     totals['tipo_irpf'], totals['cuota_irpf'], totals['total'], tipo_op, clasificacion_fiscal,
                     'emitida',
                     request.form.get('notas','')))
                fid_new = con.execute("SELECT last_insert_rowid()").fetchone()[0]
                save_factura_lineas(con, fid_new, lineas)
                con.commit()
                con.close()
                flash(f'Factura {numero} creada', 'success')
                return redirect(url_for('facturas'))
            except ValueError as exc:
                flash(str(exc), 'danger')
            except sqlite3.IntegrityError:
                flash(f'El número {numero} ya existe', 'danger')
        else:
            source_id = request.args.get('from_rectificada')
            if source_id:
                origen_row = con.execute("SELECT * FROM facturas WHERE id=?", (source_id,)).fetchone()
                if origen_row and origen_row['estado'] == 'anulada' and get_rectificativas_count_map(con, [origen_row['id']]).get(origen_row['id'], 0) == 0:
                    origen = dict(origen_row)
                    rectificativa_origen = origen
                    lineas_origen = get_factura_lineas(con, origen['id'], origen_row)
                    lineas = []
                    for linea in lineas_origen:
                        lineas.append({
                            **linea,
                            'precio_unitario': -abs(float(linea.get('precio_unitario', 0))),
                            'base_imponible': -abs(float(linea.get('base_imponible', 0))),
                            'cuota_iva': -abs(float(linea.get('cuota_iva', 0))),
                            'total': -abs(float(linea.get('total', 0))),
                        })
        next_num = next_invoice_number('R' if rectificativa_origen else 'F')
        con.close()
        return render_template('factura_form.html', cfg=config, clientes=clientes,
                               factura=None, lineas=lineas, next_num=next_num, today=date.today().isoformat(),
                               rectificativa_origen=rectificativa_origen,
                               factura_clasificaciones=FACTURA_CLASIFICACIONES,
                               emisor_missing_fields=missing_invoice_config_fields(config))

    @app.route('/facturas/<int:fid>/editar', methods=['GET', 'POST'], endpoint='factura_editar')
    def factura_editar(fid):
        con = get_db()
        factura = con.execute("SELECT * FROM facturas WHERE id=?", (fid,)).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        clientes = con.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
        config = cfg()
        factura_data = enrich_facturas_with_rectification_data(con, enrich_facturas_with_payment_data(con, [factura], include_cobros=True))[0]
        lineas = get_factura_lineas(con, fid, factura)
        fiscal_locked = factura_data['estado'] == 'anulada' or factura_data['cobros_count'] > 0
        if request.method == 'POST':
            if fiscal_locked:
                con.execute(
                    "UPDATE facturas SET fecha_vencimiento=?, notas=? WHERE id=?",
                    (request.form.get('fecha_vencimiento') or None, request.form.get('notas', ''), fid)
                )
                con.commit(); con.close()
                flash('Factura actualizada: solo vencimiento y notas, porque ya tiene cobros o está anulada', 'info')
                return redirect(url_for('factura_editar', fid=fid))
            tipo_op = request.form.get('tipo_operacion', 'nacional')
            clasificacion_fiscal = request.form.get('clasificacion_fiscal') or factura['clasificacion_fiscal'] or default_invoice_classification(tipo_op)
            serie = request.form.get('serie') or factura['serie']
            tipo_irpf = to_float(request.form.get('tipo_irpf', config.get('irpf_tipo', factura['tipo_irpf'])), 0)
            lineas = extract_invoice_line_drafts(request.form, tipo_op=tipo_op, config=config, clasificacion=clasificacion_fiscal)
            try:
                cliente_id = request.form.get('cliente_id') or None
                cliente = con.execute("SELECT * FROM clientes WHERE id=?", (cliente_id,)).fetchone() if cliente_id else None
                validate_invoice_context(config, dict(cliente) if cliente else None, tipo_op)
                factura_rectificada_id = factura['factura_rectificada_id']
                motivo_rectificacion = (request.form.get('motivo_rectificacion') or factura['motivo_rectificacion'] or '').strip()
                tipo_rectificativa, metodo_rectificacion = parse_rectificativa_fields(request.form, factura=factura)
                if serie == 'R':
                    if not factura_rectificada_id:
                        raise ValueError('Las facturas rectificativas deben estar vinculadas a una factura original anulada.')
                    origen = con.execute("SELECT id, estado FROM facturas WHERE id=?", (factura_rectificada_id,)).fetchone()
                    if not origen or origen['estado'] != 'anulada':
                        raise ValueError('La factura rectificada original debe seguir anulada.')
                    if not motivo_rectificacion:
                        raise ValueError('Indica el motivo de la rectificación.')
                else:
                    tipo_rectificativa, metodo_rectificacion = '', ''
                lineas = parse_invoice_lines(request.form, tipo_op=tipo_op, config=config, allow_negative=(serie == 'R'), clasificacion=clasificacion_fiscal)
                validate_invoice_fiscal_classification(tipo_op, clasificacion_fiscal, lineas)
                if clasificacion_fiscal in {'servicio_ue_b2b', 'entrega_intracom'}:
                    cliente_dict = dict(cliente) if cliente else {}
                    if not clean_text(cliente_dict.get('nif_iva')):
                        raise ValueError('Para aplicar la exención B2B UE, registra el NIF-IVA intracomunitario del cliente.')
                totals = totals_from_invoice_lines(lineas, tipo_op=tipo_op, tipo_irpf=tipo_irpf)
                con.execute("""UPDATE facturas SET
                    numero=?,serie=?,fecha=?,fecha_vencimiento=?,fecha_operacion=?,cliente_id=?,concepto=?,base_imponible=?,
                    tipo_iva=?,cuota_iva=?,tipo_irpf=?,cuota_irpf=?,total=?,
                    tipo_operacion=?,clasificacion_fiscal=?,motivo_rectificacion=?,tipo_rectificativa=?,metodo_rectificacion=?,notas=? WHERE id=?""",
                    (request.form.get('numero') or factura['numero'],
                     serie,
                     request.form['fecha'], request.form.get('fecha_vencimiento') or None,
                     request.form.get('fecha_operacion') or None,
                     cliente_id, totals['concepto'],
                     totals['base_imponible'], totals['tipo_iva'], totals['cuota_iva'],
                     totals['tipo_irpf'], totals['cuota_irpf'], totals['total'],
                     tipo_op, clasificacion_fiscal, motivo_rectificacion, tipo_rectificativa, metodo_rectificacion, request.form.get('notas',''), fid))
                save_factura_lineas(con, fid, lineas)
                con.commit(); con.close()
                flash('Factura actualizada', 'success')
                return redirect(url_for('factura_editar', fid=fid))
            except ValueError as exc:
                flash(str(exc), 'danger')
            except sqlite3.IntegrityError:
                flash(f"El número {request.form.get('numero') or factura['numero']} ya existe", 'danger')
        con.close()
        return render_template('factura_form.html', cfg=config, clientes=clientes,
                               factura=factura_data, lineas=lineas, next_num=None, today=date.today().isoformat(),
                               fiscal_locked=fiscal_locked,
                               factura_clasificaciones=FACTURA_CLASIFICACIONES,
                               emisor_missing_fields=missing_invoice_config_fields(config))

    @app.route('/facturas/<int:fid>', endpoint='factura_detalle')
    def factura_detalle(fid):
        con = get_db()
        factura = con.execute(
            "SELECT f.*, c.nombre as cliente_nombre, c.nif as cliente_nif, c.direccion as cliente_direccion, "
            "c.ciudad as cliente_ciudad, c.cp as cliente_cp, c.pais as cliente_pais, c.email as cliente_email "
            "FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id WHERE f.id=?",
            (fid,)
        ).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        factura_data = enrich_facturas_with_rectification_data(
            con,
            enrich_facturas_with_payment_data(con, [factura], include_cobros=True)
        )[0]
        factura_data['lineas'] = get_factura_lineas(con, fid, factura)
        factura_data['rectificativas_asociadas'] = [
            dict(row) for row in con.execute(
                "SELECT id, numero, fecha, total FROM facturas WHERE factura_rectificada_id=? ORDER BY fecha ASC, id ASC",
                (fid,)
            ).fetchall()
        ]
        con.close()
        return render_template('factura_detail.html', cfg=cfg(), factura=factura_data, today=date.today().isoformat())

    @app.route('/facturas/<int:fid>/rectificativa/nueva', endpoint='factura_rectificativa_nueva')
    def factura_rectificativa_nueva(fid):
        con = get_db()
        factura = con.execute("SELECT id, numero, estado FROM facturas WHERE id=?", (fid,)).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        if factura['estado'] != 'anulada':
            con.close()
            flash('Solo puedes crear una rectificativa desde una factura anulada', 'danger')
            return redirect(url_for('factura_editar', fid=fid))
        if get_rectificativas_count_map(con, [fid]).get(fid, 0) > 0:
            con.close()
            flash(f"La factura {factura['numero']} ya tiene una rectificativa asociada", 'info')
            return redirect(url_for('factura_editar', fid=fid))
        con.close()
        return redirect(url_for('factura_nueva', from_rectificada=fid))

    @app.route('/facturas/<int:fid>/anular', methods=['POST'], endpoint='factura_anular')
    def factura_anular(fid):
        con = get_db()
        factura = con.execute("SELECT numero, estado FROM facturas WHERE id=?", (fid,)).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        if factura['estado'] == 'anulada':
            con.close()
            flash(f"La factura {factura['numero']} ya estaba anulada", 'info')
            return redirect(url_for('facturas'))
        con.execute("UPDATE facturas SET estado='anulada', fecha_cobro=NULL WHERE id=?", (fid,))
        con.commit(); con.close()
        flash(f"Factura {factura['numero']} anulada", 'warning')
        return redirect(url_for('facturas'))

    @app.route('/facturas/<int:fid>/cobros', methods=['POST'], endpoint='factura_cobro_nuevo')
    def factura_cobro_nuevo(fid):
        con = get_db()
        factura = con.execute("SELECT * FROM facturas WHERE id=?", (fid,)).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        if factura['estado'] == 'anulada':
            con.close()
            flash('No puedes registrar cobros en una factura anulada', 'danger')
            return cobro_return_redirect(fid)
        importe = to_float(request.form.get('importe'), 0)
        if importe <= 0:
            con.close()
            flash('El importe del cobro debe ser mayor que cero', 'danger')
            return cobro_return_redirect(fid)
        cobros_map = get_cobros_map(con, [fid])
        cobrado = round2(sum(c['importe'] for c in cobros_map.get(fid, [])))
        pendiente = round2(max(0, factura['total'] - cobrado))
        if importe - pendiente > 0.009:
            con.close()
            flash('El cobro no puede superar el pendiente actual de la factura', 'danger')
            return cobro_return_redirect(fid)
        try:
            comprobante_path, comprobante_nombre = save_cobro_attachment(request.files.get('comprobante_file'))
        except ValueError as exc:
            con.close()
            flash(str(exc), 'danger')
            return cobro_return_redirect(fid)
        con.execute("""
            INSERT INTO cobros (factura_id, fecha, importe, metodo, referencia, notas, comprobante_path, comprobante_nombre)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            fid,
            request.form.get('fecha') or date.today().isoformat(),
            round2(importe),
            request.form.get('metodo') or 'transferencia',
            request.form.get('referencia') or '',
            request.form.get('notas') or '',
            comprobante_path,
            comprobante_nombre,
        ))
        refresh_factura_payment_status(con, fid)
        con.commit(); con.close()
        flash('Cobro registrado', 'success')
        return cobro_return_redirect(fid)

    @app.route('/facturas/<int:fid>/cobros/<int:cid>/eliminar', methods=['POST'], endpoint='factura_cobro_eliminar')
    def factura_cobro_eliminar(fid, cid):
        con = get_db()
        cobro = con.execute("SELECT id FROM cobros WHERE id=? AND factura_id=?", (cid, fid)).fetchone()
        if not cobro:
            con.close()
            flash('Cobro no encontrado', 'danger')
            return cobro_return_redirect(fid)
        con.execute("DELETE FROM cobros WHERE id=?", (cid,))
        refresh_factura_payment_status(con, fid)
        con.commit(); con.close()
        flash('Cobro eliminado', 'warning')
        return cobro_return_redirect(fid)

    @app.route('/facturas/<int:fid>/pdf', endpoint='factura_pdf')
    def factura_pdf(fid):
        from pdf_gen import generar_pdf_factura
        con = get_db()
        factura = con.execute(
            "SELECT f.*, c.nombre as c_nombre, c.nif as c_nif, c.direccion as c_dir, c.ciudad as c_ciudad, c.cp as c_cp, c.pais as c_pais "
            "FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id WHERE f.id=?", (fid,)
        ).fetchone()
        if not factura:
            con.close()
            flash('Factura no encontrada', 'danger')
            return redirect(url_for('facturas'))
        factura_data = dict(factura)
        factura_data['lineas'] = get_factura_lineas(con, fid, factura)
        if factura_data.get('factura_rectificada_id'):
            origen = con.execute("SELECT numero FROM facturas WHERE id=?", (factura_data['factura_rectificada_id'],)).fetchone()
            factura_data['factura_rectificada_numero'] = origen['numero'] if origen else None
        con.close()
        buf = generar_pdf_factura(factura_data, cfg())
        return send_file(buf, mimetype='application/pdf',
                         download_name=f"factura_{factura['numero']}.pdf", as_attachment=True)
