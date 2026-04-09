import io
import csv
from flask import render_template, request, redirect, url_for, flash, send_file
from datetime import date

from extensions import get_db, cfg
from constants import UMBRAL_347
from services.invoice_lines import get_factura_lineas_map, totals_from_invoice_lines


def _table_exists(con, name):
    r = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
    return r is not None


def register(app):
    @app.route('/modelo-347', endpoint='modelo_347')
    def modelo_347():
        year = int(request.args.get('year', date.today().year))
        con = get_db()

        clientes_rows = con.execute("""
            SELECT c.id, c.nombre, c.nif, c.tipo,
                   COALESCE(SUM(f.base_imponible), 0) as total_ops,
                   COALESCE(SUM(f.cuota_iva), 0) as total_iva,
                   COUNT(f.id) as num_facturas
            FROM clientes c
            JOIN facturas f ON f.cliente_id = c.id
            WHERE strftime('%Y', f.fecha) = ? AND f.estado != 'anulada'
            GROUP BY c.id
            ORDER BY total_ops DESC
        """, (str(year),)).fetchall()

        proveedores_rows = con.execute("""
            SELECT COALESCE(p.id, 0) as pid,
                   COALESCE(p.nombre, g.proveedor) as nombre,
                   COALESCE(p.nif, g.nif_proveedor) as nif,
                   COALESCE(p.tipo, 'nacional') as tipo,
                   COALESCE(SUM(g.base_imponible), 0) as total_ops,
                   COALESCE(SUM(g.cuota_iva), 0) as total_iva,
                   COUNT(g.id) as num_gastos
            FROM gastos g
            LEFT JOIN proveedores p ON g.proveedor_id = p.id
            WHERE strftime('%Y', g.fecha) = ?
            GROUP BY COALESCE(p.id, g.nif_proveedor, g.proveedor)
            ORDER BY total_ops DESC
        """, (str(year),)).fetchall()

        con.close()

        clientes_347 = [dict(r) for r in clientes_rows if r['total_ops'] >= UMBRAL_347]
        clientes_bajo = [dict(r) for r in clientes_rows if r['total_ops'] < UMBRAL_347]
        proveedores_347 = [dict(r) for r in proveedores_rows if r['total_ops'] >= UMBRAL_347]
        proveedores_bajo = [dict(r) for r in proveedores_rows if r['total_ops'] < UMBRAL_347]

        years = list(range(date.today().year, date.today().year - 5, -1))

        return render_template('modelo_347.html',
            cfg=cfg(), year=year, years=years,
            clientes_347=clientes_347, clientes_bajo=clientes_bajo,
            proveedores_347=proveedores_347, proveedores_bajo=proveedores_bajo,
            umbral=UMBRAL_347,
            hay_obligacion=bool(clientes_347 or proveedores_347),
        )

    @app.route('/libros-registro', endpoint='libros_registro')
    def libros_registro():
        year = int(request.args.get('year', date.today().year))
        libro = request.args.get('libro', 'ingresos')
        con = get_db()

        if libro == 'ingresos':
            rows = con.execute("""
                SELECT f.*, c.nombre as cliente_nombre, c.nif as cliente_nif,
                       c.pais as cliente_pais, c.nif_iva as cliente_nif_iva
                FROM facturas f
                LEFT JOIN clientes c ON f.cliente_id = c.id
                WHERE strftime('%Y', f.fecha) = ? AND f.estado != 'anulada'
                ORDER BY f.fecha ASC, f.numero ASC
            """, (str(year),)).fetchall()
            lineas_map = get_factura_lineas_map(con, rows)

            def trimestre(fecha_str):
                m = int(fecha_str[5:7])
                return (m - 1) // 3 + 1

            data = []
            for row in rows:
                factura = dict(row, trimestre=trimestre(row['fecha']))
                resumen = totals_from_invoice_lines(lineas_map.get(row['id'], []), factura['tipo_operacion'], factura['tipo_irpf'])
                factura['iva_resumen'] = resumen['iva_resumen']
                factura['irpf_resumen'] = resumen['irpf_resumen']
                data.append(factura)

        elif libro == 'gastos':
            rows = con.execute("""
                SELECT * FROM gastos
                WHERE strftime('%Y', fecha) = ?
                ORDER BY fecha ASC, id ASC
            """, (str(year),)).fetchall()
            data = [dict(r) for r in rows]

        elif libro == 'inversion':
            rows = con.execute("""
                SELECT * FROM gastos
                WHERE strftime('%Y', fecha) = ? AND es_bien_inversion = 1
                ORDER BY fecha ASC
            """, (str(year),)).fetchall()
            data = [dict(r) for r in rows]

        elif libro == 'suplidos':
            rows = con.execute("""
                SELECT * FROM provisiones
                WHERE strftime('%Y', fecha) = ?
                ORDER BY fecha ASC
            """, (str(year),)).fetchall() if _table_exists(con, 'provisiones') else []
            data = [dict(r) for r in rows]
        else:
            data = []

        years_f = con.execute("SELECT DISTINCT strftime('%Y',fecha) as y FROM facturas ORDER BY y DESC").fetchall()
        years_g = con.execute("SELECT DISTINCT strftime('%Y',fecha) as y FROM gastos ORDER BY y DESC").fetchall()
        years_all = sorted(set([r['y'] for r in years_f if r['y']] + [r['y'] for r in years_g if r['y']]), reverse=True)
        if not years_all:
            years_all = [str(date.today().year)]

        con.close()
        return render_template('libros_registro.html', cfg=cfg(),
            data=data, libro=libro, selected_year=year, years=years_all)

    @app.route('/libros-registro/excel', endpoint='libros_excel')
    def libros_excel():
        from libros_excel_gen import generar_libros_excel
        year = int(request.args.get('year', date.today().year))
        con = get_db()

        facturas = con.execute("""
            SELECT f.*, c.nombre as cliente_nombre, c.nif as cliente_nif,
                   c.nif_iva as cliente_nif_iva, c.pais as cliente_pais
            FROM facturas f LEFT JOIN clientes c ON f.cliente_id = c.id
            WHERE strftime('%Y', f.fecha) = ? AND f.estado != 'anulada'
            ORDER BY f.fecha ASC, f.numero ASC
        """, (str(year),)).fetchall()
        lineas_map = get_factura_lineas_map(con, facturas)

        gastos = con.execute("""
            SELECT * FROM gastos WHERE strftime('%Y', fecha) = ?
            ORDER BY fecha ASC, id ASC
        """, (str(year),)).fetchall()

        bienes = con.execute("""
            SELECT * FROM gastos WHERE strftime('%Y', fecha) = ? AND es_bien_inversion = 1
            ORDER BY fecha ASC
        """, (str(year),)).fetchall()

        config = cfg()
        con.close()

        facturas_export = []
        for factura in facturas:
            factura_dict = dict(factura)
            resumen = totals_from_invoice_lines(lineas_map.get(factura['id'], []), factura['tipo_operacion'], factura['tipo_irpf'])
            factura_dict['iva_resumen'] = resumen['iva_resumen']
            factura_dict['irpf_resumen'] = resumen['irpf_resumen']
            facturas_export.append(factura_dict)

        buf = generar_libros_excel(facturas_export,
                                    [dict(g) for g in gastos],
                                    [dict(b) for b in bienes],
                                    config, year)
        return send_file(buf,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            download_name=f"{year}_{config.get('nif','NIF')}_T_LibrosRegistro.xlsx",
            as_attachment=True)

    @app.route('/libros-registro/csv', endpoint='libros_csv')
    def libros_csv():
        year = int(request.args.get('year', date.today().year))
        libro = request.args.get('libro', 'ingresos')
        con = get_db()
        buf = io.StringIO()
        w = csv.writer(buf)

        if libro == 'ingresos':
            rows = con.execute("""
                SELECT f.*, c.nombre as cliente_nombre, c.nif as cliente_nif
                FROM facturas f LEFT JOIN clientes c ON f.cliente_id=c.id
                WHERE strftime('%Y',f.fecha)=? AND f.estado!='anulada'
                ORDER BY f.fecha, f.numero
            """, (str(year),)).fetchall()
            lineas_map = get_factura_lineas_map(con, rows)
            w.writerow(['Ejercicio','Trimestre','Fecha','Tipo Factura','Serie','Número','NIF Cliente',
                        'Cliente','Concepto','Base Imponible','Tipo IVA %','Cuota IVA',
                        'IRPF %','Cuota IRPF','Total','Tipo Operación','Estado Cobro'])
            for f in rows:
                m = int(f['fecha'][5:7]); t = (m-1)//3+1
                tipo = 'R' if f['serie']=='R' else 'S' if f['tipo_operacion']!='nacional' else 'F'
                resumen = totals_from_invoice_lines(lineas_map.get(f['id'], []), f['tipo_operacion'], f['tipo_irpf'])
                w.writerow([year, t, f['fecha'], tipo, f['serie'], f['numero'],
                            f['cliente_nif'] or '', f['cliente_nombre'] or '',
                            f['concepto'], f['base_imponible'], resumen['iva_resumen'], f['cuota_iva'],
                            resumen['irpf_resumen'], f['cuota_irpf'], f['total'],
                            f['tipo_operacion'], f['estado']])
        elif libro == 'gastos':
            rows = con.execute("SELECT * FROM gastos WHERE strftime('%Y',fecha)=? ORDER BY fecha,id", (str(year),)).fetchall()
            w.writerow(['Ejercicio','Trimestre','Nº Recepción','Fecha','Nº Factura Proveedor','NIF Proveedor',
                        'Proveedor','Concepto','Base Imponible','Tipo IVA %','Cuota IVA',
                        'IVA Deducible','Total','Categoría','Deducible IRPF %','Bien Inversión'])
            for g in rows:
                m = int(g['fecha'][5:7]); t = (m-1)//3+1
                w.writerow([year, t, g['numero_recepcion'] or '', g['fecha'], g['numero_factura'] or '', g['nif_proveedor'] or '',
                            g['proveedor'], g['concepto'], g['base_imponible'], g['tipo_iva'],
                            g['cuota_iva'], g['cuota_iva_deducible'], g['total'],
                            g['categoria'], g['deducible_irpf_pct'],
                            'Sí' if g['es_bien_inversion'] else 'No'])

        con.close()
        buf.seek(0)
        return send_file(io.BytesIO(buf.getvalue().encode('utf-8-sig')),
                         mimetype='text/csv',
                         download_name=f'libro_{libro}_{year}.csv',
                         as_attachment=True)
