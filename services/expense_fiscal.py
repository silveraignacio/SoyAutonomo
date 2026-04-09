from utils import to_float, round2, clean_text
from constants import GASTO_TRATAMIENTOS


def default_gasto_origen(cat):
    if cat == 'intracomunitario':
        return 'ue'
    if cat in ('ss', 'seguro', 'financieros'):
        return 'sin_iva'
    return 'interior'


def default_gasto_tratamiento(cat, origen=None):
    origen = origen or default_gasto_origen(cat)
    if origen == 'ue':
        return 'intracom_autorepercusion'
    if origen == 'importacion':
        return 'importacion_deducible'
    if origen == 'sin_iva' or cat in ('ss', 'seguro', 'financieros'):
        return 'sin_iva_exento'
    return 'interior_deducible'


def gasto_tratamientos_por_origen():
    return [
        {'value': value, 'label': label, 'origins': sorted(origins)}
        for value, label, origins in GASTO_TRATAMIENTOS
    ]


def normalize_gasto_fiscal_fields(form):
    cat = form.get('categoria', 'otros')
    origen = form.get('origen_fiscal') or default_gasto_origen(cat)
    tratamiento = form.get('tratamiento_iva') or default_gasto_tratamiento(cat, origen)
    allowed_tratamientos = {
        value for value, _label, origins in GASTO_TRATAMIENTOS
        if origen in origins
    }
    if tratamiento not in allowed_tratamientos:
        raise ValueError('Selecciona un tratamiento de IVA coherente con el origen fiscal del gasto.')

    base = to_float(form.get('base_imponible'), 0)
    tipo_iva = to_float(form.get('tipo_iva'), 21)
    cuota_iva = round2(base * tipo_iva / 100)
    irpf_pct = to_float(form.get('deducible_irpf_pct'), 100)

    iva_pct = 100.0
    if cat == 'vehiculo':
        iva_pct = 50.0
    elif cat == 'suministros_hogar':
        iva_pct = to_float(form.get('pct_afectacion'), 30)

    if tratamiento == 'sin_iva_exento' or origen == 'sin_iva' or cat in ('ss', 'seguro', 'financieros'):
        tipo_iva = 0.0
        cuota_iva = 0.0
        cuota_iva_deducible = 0.0
    elif tratamiento == 'interior_no_deducible':
        cuota_iva_deducible = 0.0
    else:
        if origen == 'ue' and tratamiento == 'intracom_autorepercusion':
            if not clean_text(form.get('nif_proveedor')):
                raise ValueError('Las compras UE deben guardar el NIF-IVA del proveedor.')
            if tipo_iva <= 0:
                raise ValueError('Las compras UE con autorepercusión necesitan un tipo de IVA de referencia.')
        cuota_iva_deducible = round2(cuota_iva * iva_pct / 100)

    total = round2(base + cuota_iva)
    return {
        'categoria': cat,
        'origen_fiscal': origen,
        'tratamiento_iva': tratamiento,
        'base_imponible': base,
        'tipo_iva': tipo_iva,
        'cuota_iva': cuota_iva,
        'cuota_iva_deducible': cuota_iva_deducible,
        'total': total,
        'deducible_irpf_pct': irpf_pct,
    }
