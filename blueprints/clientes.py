from flask import render_template, request, redirect, url_for, flash

from extensions import get_db, cfg


def register(app):
    @app.route('/clientes', endpoint='clientes')
    def clientes():
        con = get_db()
        rows = con.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
        con.close()
        return render_template('clientes.html', cfg=cfg(), clientes=rows)

    @app.route('/clientes/nuevo', methods=['GET', 'POST'], endpoint='cliente_nuevo')
    def cliente_nuevo():
        if request.method == 'POST':
            con = get_db()
            con.execute("""INSERT INTO clientes (nombre,nif,direccion,ciudad,cp,pais,email,tipo,persona_tipo,nif_iva,vies_validado,vies_fecha,notas)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (request.form['nombre'], request.form.get('nif',''),
                 request.form.get('direccion',''), request.form.get('ciudad',''),
                 request.form.get('cp',''), request.form.get('pais','España'),
                 request.form.get('email',''), request.form.get('tipo','nacional'),
                 request.form.get('persona_tipo','empresa'),
                 request.form.get('nif_iva',''), int(request.form.get('vies_validado','0')),
                 request.form.get('vies_fecha') or None, request.form.get('notas','')))
            con.commit(); con.close()
            flash('Cliente creado correctamente', 'success')
            return redirect(url_for('clientes'))
        return render_template('cliente_form.html', cfg=cfg(), cliente=None)

    @app.route('/clientes/<int:cid>/editar', methods=['GET', 'POST'], endpoint='cliente_editar')
    def cliente_editar(cid):
        con = get_db()
        cliente = con.execute("SELECT * FROM clientes WHERE id=?", (cid,)).fetchone()
        if request.method == 'POST':
            con.execute("""UPDATE clientes SET nombre=?,nif=?,direccion=?,ciudad=?,cp=?,pais=?,email=?,tipo=?,persona_tipo=?,nif_iva=?,vies_validado=?,vies_fecha=?,notas=?
                           WHERE id=?""",
                (request.form['nombre'], request.form.get('nif',''),
                 request.form.get('direccion',''), request.form.get('ciudad',''),
                 request.form.get('cp',''), request.form.get('pais','España'),
                 request.form.get('email',''), request.form.get('tipo','nacional'),
                 request.form.get('persona_tipo','empresa'),
                 request.form.get('nif_iva',''), int(request.form.get('vies_validado','0')),
                 request.form.get('vies_fecha') or None, request.form.get('notas',''), cid))
            con.commit(); con.close()
            flash('Cliente actualizado', 'success')
            return redirect(url_for('clientes'))
        con.close()
        return render_template('cliente_form.html', cfg=cfg(), cliente=cliente)

    @app.route('/clientes/<int:cid>/eliminar', methods=['POST'], endpoint='cliente_eliminar')
    def cliente_eliminar(cid):
        con = get_db()
        con.execute("DELETE FROM clientes WHERE id=?", (cid,))
        con.commit(); con.close()
        flash('Cliente eliminado', 'info')
        return redirect(url_for('clientes'))
