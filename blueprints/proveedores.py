from flask import render_template, request, redirect, url_for, flash

from extensions import get_db, cfg


def register(app):
    @app.route('/proveedores', endpoint='proveedores')
    def proveedores():
        con = get_db()
        rows = con.execute("SELECT * FROM proveedores ORDER BY nombre").fetchall()
        con.close()
        return render_template('proveedores.html', cfg=cfg(), proveedores=rows)

    @app.route('/proveedores/nuevo', methods=['GET', 'POST'], endpoint='proveedor_nuevo')
    def proveedor_nuevo():
        if request.method == 'POST':
            con = get_db()
            con.execute("""INSERT INTO proveedores (nombre,nif,direccion,ciudad,cp,pais,email,tipo,nif_iva,vies_validado,vies_fecha,notas)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (request.form['nombre'], request.form.get('nif',''),
                 request.form.get('direccion',''), request.form.get('ciudad',''),
                 request.form.get('cp',''), request.form.get('pais','España'),
                 request.form.get('email',''), request.form.get('tipo','nacional'),
                 request.form.get('nif_iva',''), int(request.form.get('vies_validado','0')),
                 request.form.get('vies_fecha') or None, request.form.get('notas','')))
            con.commit(); con.close()
            flash('Proveedor creado correctamente', 'success')
            return redirect(url_for('proveedores'))
        return render_template('proveedor_form.html', cfg=cfg(), proveedor=None)

    @app.route('/proveedores/<int:pid>/editar', methods=['GET', 'POST'], endpoint='proveedor_editar')
    def proveedor_editar(pid):
        con = get_db()
        proveedor = con.execute("SELECT * FROM proveedores WHERE id=?", (pid,)).fetchone()
        if request.method == 'POST':
            con.execute("""UPDATE proveedores SET nombre=?,nif=?,direccion=?,ciudad=?,cp=?,pais=?,email=?,tipo=?,nif_iva=?,vies_validado=?,vies_fecha=?,notas=?
                           WHERE id=?""",
                (request.form['nombre'], request.form.get('nif',''),
                 request.form.get('direccion',''), request.form.get('ciudad',''),
                 request.form.get('cp',''), request.form.get('pais','España'),
                 request.form.get('email',''), request.form.get('tipo','nacional'),
                 request.form.get('nif_iva',''), int(request.form.get('vies_validado','0')),
                 request.form.get('vies_fecha') or None, request.form.get('notas',''), pid))
            con.commit(); con.close()
            flash('Proveedor actualizado', 'success')
            return redirect(url_for('proveedores'))
        con.close()
        return render_template('proveedor_form.html', cfg=cfg(), proveedor=proveedor)

    @app.route('/proveedores/<int:pid>/eliminar', methods=['POST'], endpoint='proveedor_eliminar')
    def proveedor_eliminar(pid):
        con = get_db()
        con.execute("DELETE FROM proveedores WHERE id=?", (pid,))
        con.commit(); con.close()
        flash('Proveedor eliminado', 'info')
        return redirect(url_for('proveedores'))
