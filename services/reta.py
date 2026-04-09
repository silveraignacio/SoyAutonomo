from extensions import get_db
from utils import round2
from constants import RETA_TRAMOS


def reta_tramo_para(rendimiento_mensual):
    """Devuelve la fila del tramo que corresponde al rendimiento neto mensual."""
    for tramo in RETA_TRAMOS:
        limite = tramo[1]
        if limite is None or rendimiento_mensual <= limite:
            return tramo
    return RETA_TRAMOS[-1]


def reta_calcular_estimacion(year):
    """
    Calcula el rendimiento neto estimado del año y sugiere el tramo.
    Rendimiento neto = (ingresos - gastos_deducibles) × 0,95
    """
    con = get_db()
    ingresos = con.execute(
        "SELECT COALESCE(SUM(base_imponible),0) as s FROM facturas "
        "WHERE strftime('%Y',fecha)=? AND estado!='anulada'", (str(year),)
    ).fetchone()['s']
    gastos = con.execute(
        "SELECT COALESCE(SUM(base_imponible * deducible_irpf_pct/100),0) as s "
        "FROM gastos WHERE strftime('%Y',fecha)=?", (str(year),)
    ).fetchone()['s']
    # Excluir la propia cuota RETA de los gastos (para no crear circularidad)
    gastos_reta = con.execute(
        "SELECT COALESCE(SUM(importe),0) as s FROM pagos_reta WHERE year=?", (year,)
    ).fetchone()['s']
    con.close()
    gastos_sin_reta = max(0, gastos - gastos_reta)
    rto_bruto = ingresos - gastos_sin_reta
    rto_neto_anual = round2(rto_bruto * 0.95)
    rto_neto_mensual = round2(rto_neto_anual / 12)
    tramo = reta_tramo_para(max(0, rto_neto_mensual))
    return {
        'ingresos': round2(ingresos),
        'gastos_sin_reta': round2(gastos_sin_reta),
        'rto_neto_anual': rto_neto_anual,
        'rto_neto_mensual': rto_neto_mensual,
        'tramo': tramo,
    }
