import json
import os as _os

from flask import render_template, request, redirect, url_for, flash, send_file, send_from_directory

from config import DB
from extensions import get_db, cfg
from services.uploads import save_logo_upload
from services.invoice_fiscal import missing_invoice_config_fields


def register(app):
    @app.route('/configuracion', methods=['GET', 'POST'], endpoint='configuracion')
    def configuracion():
        if request.method == 'POST':
            con = get_db()
            for key in ['nombre','nif','direccion','ciudad','cp','pais','email','telefono','iban',
                        'irpf_tipo','fecha_inicio_actividad','nif_iva_propio',
                        'serie_defecto','vencimiento_dias','pie_factura']:
                con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", (key, request.form.get(key,'')))
            epigrafes = [e.strip() for e in request.form.getlist('epigrafe_iae[]') if e.strip()]
            con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", ('epigrafe_iae', json.dumps(epigrafes)))
            con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", ('setup_skipped', '0'))
            try:
                logo_path = save_logo_upload(request.files.get('logo_file'))
                if logo_path:
                    con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", ('logo_path', logo_path))
            except ValueError as exc:
                con.close()
                flash(str(exc), 'danger')
                return redirect(url_for('configuracion'))
            con.commit(); con.close()
            flash('Configuración guardada', 'success')
            return redirect(url_for('configuracion'))
        return render_template('configuracion.html', cfg=cfg())

    @app.route('/manual', endpoint='manual_redirect')
    def manual_redirect():
        return redirect('/manual/')

    @app.route('/manual/', endpoint='manual')
    def manual():
        return send_from_directory('static/manual', 'index.html')

    @app.route('/manual/<path:filename>', endpoint='manual_static')
    def manual_static(filename):
        base = _os.path.join('static', 'manual')
        full = _os.path.join(base, filename)
        if _os.path.isdir(full):
            return send_from_directory(full, 'index.html')
        return send_from_directory(base, filename)

    @app.route('/configuracion/backup', endpoint='configuracion_backup')
    def configuracion_backup():
        from datetime import date as _date
        fname = f"openautonomo_backup_{_date.today().isoformat()}.db"
        return send_file(DB, mimetype='application/octet-stream',
                         download_name=fname, as_attachment=True)

    @app.route('/setup-negocio', methods=['GET', 'POST'], endpoint='setup_negocio')
    def setup_negocio():
        config = cfg()
        if request.method == 'POST':
            action = request.form.get('action', 'save')
            con = get_db()
            if action == 'skip':
                con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", ('setup_skipped', '1'))
                con.commit()
                con.close()
                flash('Has omitido la configuración inicial. Verás un aviso hasta completar los datos del negocio.', 'warning')
                return redirect(url_for('dashboard'))
            for key in ['nombre','nif','direccion','ciudad','cp','pais','email','telefono','iban']:
                con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", (key, request.form.get(key,'')))
            con.execute("INSERT OR REPLACE INTO config (key,value) VALUES (?,?)", ('setup_skipped', '0'))
            con.commit()
            con.close()
            updated = cfg()
            missing = missing_invoice_config_fields(updated)
            if missing:
                flash('Aún faltan datos obligatorios del negocio: ' + ', '.join(missing) + '.', 'danger')
                return redirect(url_for('setup_negocio'))
            flash('Datos del negocio guardados. Ya puedes emitir facturas.', 'success')
            return redirect(url_for('dashboard'))
        return render_template('setup_negocio.html', cfg=config, missing_fields=missing_invoice_config_fields(config))
