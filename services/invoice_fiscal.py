from utils import clean_text
from constants import FACTURA_CLASIFICACIONES


def missing_invoice_config_fields(config):
    required = {
        'nombre': 'nombre o razón social',
        'nif': 'NIF del emisor',
        'direccion': 'dirección del emisor',
        'cp': 'código postal del emisor',
        'ciudad': 'ciudad del emisor',
        'pais': 'país del emisor',
    }
    return [label for key, label in required.items() if not clean_text(config.get(key))]


def invoice_classification_options(tipo_op):
    return FACTURA_CLASIFICACIONES.get(tipo_op or 'nacional', FACTURA_CLASIFICACIONES['nacional'])


def default_invoice_classification(tipo_op):
    return invoice_classification_options(tipo_op)[0][0]


def validate_invoice_fiscal_classification(tipo_op, clasificacion, lineas):
    allowed = {value for value, _label in invoice_classification_options(tipo_op)}
    if clasificacion not in allowed:
        raise ValueError('Selecciona una clasificación fiscal válida para el tipo de operación.')
    if tipo_op == 'nacional':
        has_iva = any(abs(linea['tipo_iva']) > 0.009 or abs(linea['cuota_iva']) > 0.009 for linea in lineas)
        if clasificacion == 'sujeta_no_exenta' and not has_iva:
            raise ValueError('Las operaciones nacionales sujetas y no exentas deben llevar cuota de IVA en las líneas.')
        if clasificacion in {'exenta', 'no_sujeta'} and has_iva:
            raise ValueError('Las operaciones nacionales exentas o no sujetas deben ir sin cuota de IVA interior.')
    elif clasificacion == 'servicio_ue_b2c':
        # B2C UE: IVA español aplica (art. 70 LIVA), debe llevar cuota de IVA
        has_iva = any(abs(linea['tipo_iva']) > 0.009 or abs(linea['cuota_iva']) > 0.009 for linea in lineas)
        if not has_iva:
            raise ValueError('Los servicios B2C intracomunitarios deben llevar IVA español (no hay inversión del sujeto pasivo para particulares).')
    elif any(abs(linea['tipo_iva']) > 0.009 or abs(linea['cuota_iva']) > 0.009 for linea in lineas):
        raise ValueError('Las operaciones UE o extra-UE no deben llevar cuota de IVA interior en este flujo.')


def validate_invoice_client(cliente, tipo_op):
    if not cliente:
        raise ValueError('Selecciona un cliente válido antes de emitir la factura.')
    if not clean_text(cliente.get('nombre')):
        raise ValueError('El cliente debe tener nombre o razón social.')
    if not clean_text(cliente.get('direccion')):
        raise ValueError('El cliente debe tener dirección para emitir una factura completa.')
    if not clean_text(cliente.get('pais')):
        raise ValueError('El cliente debe tener país informado.')
    if tipo_op == 'ue':
        pass  # validación de NIF-IVA/VIES se hace en el nivel de clasificación fiscal
    else:
        if not clean_text(cliente.get('nif')):
            raise ValueError('El cliente debe tener NIF/CIF para emitir esta factura.')


def validate_invoice_context(config, cliente, tipo_op):
    missing_cfg = missing_invoice_config_fields(config)
    if missing_cfg:
        raise ValueError('Completa antes tus datos fiscales como emisor en Configuración: ' + ', '.join(missing_cfg) + '.')
    validate_invoice_client(cliente, tipo_op)


def parse_rectificativa_fields(form, factura=None):
    serie = form.get('serie') or (factura['serie'] if factura else 'F')
    tipo_rectificativa = clean_text(form.get('tipo_rectificativa') or (factura['tipo_rectificativa'] if factura else ''))
    metodo_rectificacion = clean_text(form.get('metodo_rectificacion') or (factura['metodo_rectificacion'] if factura else 'sustitucion'))
    if serie != 'R':
        return '', ''
    if tipo_rectificativa not in {'R1', 'R2', 'R3', 'R4', 'R5'}:
        raise ValueError('Selecciona el tipo AEAT de la factura rectificativa (R1-R5).')
    if metodo_rectificacion not in {'sustitucion', 'diferencias'}:
        raise ValueError('Selecciona si la rectificación es por sustitución o por diferencias.')
    return tipo_rectificativa, metodo_rectificacion
