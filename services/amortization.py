from datetime import date

from extensions import get_db


def amortizacion_para_anno(asset, year):
    """Calcula la cuota de amortización de un bien para el año dado.
    Devuelve 0.0 si el bien ya está totalmente amortizado o no había empezado ese año."""
    try:
        compra = date.fromisoformat(asset['fecha_compra'])
    except (ValueError, TypeError):
        return 0.0
    vida = max(int(asset['vida_util_anos'] or 1), 1)
    cuota_anual = float(asset['cuota_anual_override'] or 0) or float(asset['valor_compra'] or 0) / vida
    anno_fin = compra.year + vida - 1
    if year > anno_fin or year < compra.year:
        return 0.0
    # Primer año: prorrateo por meses desde fecha de compra
    if year == compra.year:
        meses = 13 - compra.month  # mes de compra incluido
        return round(cuota_anual * meses / 12, 2)
    return round(cuota_anual, 2)


def total_amortizaciones_anno(year):
    """Devuelve el total de amortizaciones deducibles para el año."""
    con = get_db()
    assets = con.execute("SELECT * FROM amortizaciones").fetchall()
    con.close()
    return sum(amortizacion_para_anno(a, year) for a in assets)
