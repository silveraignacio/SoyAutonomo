from flask import render_template, request, redirect, url_for, flash
from datetime import date
from collections import defaultdict

from extensions import get_db, cfg
from services.fiscal_calendar import (
    generar_obligaciones_year, _mes_inicio_actividad,
    _tiene_ops_347, _trimestres_con_categoria_irpf,
)


def register(app):
    @app.route('/calendario-fiscal', endpoint='calendario_fiscal')
    def calendario_fiscal():
        today = date.today()
        year = int(request.args.get('year', today.year))
        config = cfg()
        con = get_db()

        rows = con.execute(
            "SELECT * FROM obligaciones_fiscales WHERE year=?", (year,)
        ).fetchall()
        estados_map = {(r['periodo'], r['modelo']): dict(r) for r in rows}

        rows_prev = con.execute(
            "SELECT * FROM obligaciones_fiscales WHERE year=?", (year - 1,)
        ).fetchall()
        estados_map_prev = {(r['periodo'], r['modelo']): dict(r) for r in rows_prev}

        con.close()

        mes_ini_year = _mes_inicio_actividad(config, year)
        mes_ini_prev = _mes_inicio_actividad(config, year - 1)

        incluir_347_year = _tiene_ops_347(year)
        incluir_347_prev = _tiene_ops_347(year - 1)
        t111_year  = _trimestres_con_categoria_irpf(year,     'profesionales')
        t115_year  = _trimestres_con_categoria_irpf(year,     'alquiler')
        t111_prev  = _trimestres_con_categoria_irpf(year - 1, 'profesionales')
        t115_prev  = _trimestres_con_categoria_irpf(year - 1, 'alquiler')

        items_year = generar_obligaciones_year(year, mes_inicio=mes_ini_year, incluir_347=incluir_347_year,
                                               trimestres_111=t111_year, trimestres_115=t115_year)

        items_prev = [i for i in generar_obligaciones_year(year - 1, mes_inicio=mes_ini_prev, incluir_347=incluir_347_prev,
                                                           trimestres_111=t111_prev, trimestres_115=t115_prev)
                      if i['fecha_vencimiento'][:4] == str(year)]

        def enrich(items, estados, base_year):
            result = []
            for item in items:
                key = (item['periodo'], item['modelo'])
                saved = estados.get(key, {})
                dl = date.fromisoformat(item['fecha_vencimiento'])
                diff = (dl - today).days
                estado = saved.get('estado', 'pendiente')
                result.append({
                    **item,
                    'year': base_year,
                    'id': saved.get('id'),
                    'estado': estado,
                    'fecha_presentacion': saved.get('fecha_presentacion'),
                    'importe': saved.get('importe'),
                    'notas': saved.get('notas', ''),
                    'dias_restantes': diff,
                    'vencido': diff < 0 and estado == 'pendiente',
                    'urgente': 0 <= diff <= 7 and estado == 'pendiente',
                    'proximo': 8 <= diff <= 30 and estado == 'pendiente',
                })
            return result

        obligaciones_prev = enrich(items_prev, estados_map_prev, year - 1)
        obligaciones_year = enrich(items_year, estados_map, year)

        por_mes = defaultdict(list)
        for ob in obligaciones_prev + obligaciones_year:
            mes_key = ob['fecha_vencimiento'][:7]
            por_mes[mes_key].append(ob)

        meses_order = sorted(por_mes.keys())
        meses = [{'mes': m, 'items': por_mes[m]} for m in meses_order]

        years = list(range(today.year - 1, today.year + 2))

        total = len(obligaciones_year)
        presentados = sum(1 for o in obligaciones_year if o['estado'] == 'presentado')
        vencidos = sum(1 for o in obligaciones_year if o['vencido'])

        return render_template('calendario_fiscal.html',
            cfg=cfg(), year=year, years=years,
            meses=meses, today=today,
            total=total, presentados=presentados, vencidos=vencidos,
            obligaciones_prev=obligaciones_prev)

    @app.route('/calendario-fiscal/obligacion', methods=['POST'], endpoint='calendario_fiscal_obligacion')
    def calendario_fiscal_obligacion():
        year = int(request.form['year'])
        periodo = request.form['periodo']
        modelo = request.form['modelo']
        estado = request.form.get('estado', 'pendiente')
        fecha_presentacion = request.form.get('fecha_presentacion') or None
        importe_str = request.form.get('importe', '').strip()
        importe = float(importe_str) if importe_str else None
        notas = request.form.get('notas', '')

        items = generar_obligaciones_year(year)
        fecha_vencimiento = next(
            (i['fecha_vencimiento'] for i in items if i['periodo'] == periodo and i['modelo'] == modelo),
            None
        )
        if not fecha_vencimiento:
            items_prev = generar_obligaciones_year(year - 1)
            fecha_vencimiento = next(
                (i['fecha_vencimiento'] for i in items_prev if i['periodo'] == periodo and i['modelo'] == modelo),
                date.today().isoformat()
            )

        con = get_db()
        con.execute("""
            INSERT INTO obligaciones_fiscales (year, periodo, modelo, fecha_vencimiento, estado, fecha_presentacion, importe, notas)
            VALUES (?,?,?,?,?,?,?,?)
            ON CONFLICT(year, periodo, modelo) DO UPDATE SET
                estado=excluded.estado,
                fecha_presentacion=excluded.fecha_presentacion,
                importe=excluded.importe,
                notas=excluded.notas
        """, (year, periodo, modelo, fecha_vencimiento, estado, fecha_presentacion, importe, notas))
        con.commit()
        con.close()
        flash(f'Modelo {modelo} ({periodo}) actualizado', 'success')
        return redirect(url_for('calendario_fiscal', year=year))
