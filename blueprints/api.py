from flask import request, jsonify
from datetime import date

from extensions import get_db
from services.fiscal_reports import get_trimestre_data


def register(app):
    @app.route('/api/cliente/<int:cid>', endpoint='api_cliente')
    def api_cliente(cid):
        con = get_db()
        c = con.execute("SELECT * FROM clientes WHERE id=?", (cid,)).fetchone()
        con.close()
        if c: return jsonify(dict(c))
        return jsonify({}), 404

    @app.route('/api/proveedor/<int:pid>', endpoint='api_proveedor')
    def api_proveedor(pid):
        con = get_db()
        p = con.execute("SELECT * FROM proveedores WHERE id=?", (pid,)).fetchone()
        con.close()
        if p: return jsonify(dict(p))
        return jsonify({}), 404

    @app.route('/api/proveedores/nuevo', methods=['POST'], endpoint='api_proveedor_nuevo')
    def api_proveedor_nuevo():
        data = request.get_json(silent=True) or request.form
        nombre = (data.get('nombre') or '').strip()
        if not nombre:
            return jsonify({'error': 'El nombre es obligatorio'}), 400
        con = get_db()
        cur = con.execute(
            """INSERT INTO proveedores (nombre,nif,direccion,ciudad,cp,pais,email,tipo,nif_iva,vies_validado,vies_fecha,notas)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (nombre, (data.get('nif') or '').strip(),
             data.get('direccion',''), data.get('ciudad',''),
             data.get('cp',''), data.get('pais','España'),
             data.get('email',''), data.get('tipo','nacional'),
             data.get('nif_iva',''), int(data.get('vies_validado',0) or 0),
             data.get('vies_fecha') or None, data.get('notas',''))
        )
        new_id = cur.lastrowid
        p = con.execute("SELECT * FROM proveedores WHERE id=?", (new_id,)).fetchone()
        con.commit(); con.close()
        return jsonify(dict(p)), 201

    @app.route('/api/stats', endpoint='api_stats')
    def api_stats():
        year = int(request.args.get('year', date.today().year))
        data = []
        for t in range(1, 5):
            d = get_trimestre_data(year, t)
            data.append({'t': t, 'ingresos': d['ingresos_acc'], 'resultado_303': d['resultado_303'], 'resultado_130': d['resultado_130']})
        return jsonify(data)
