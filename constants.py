RETA_TRAMOS = [
    # (tramo, limite_sup_mensual, base_min, base_max, cuota_min)
    # limite_sup_mensual=None → sin límite superior
    (1,  670.00,    735.29, 4720.50, 231.62),
    (2,  900.00,    816.99, 4720.50, 257.35),
    (3,  1166.70,   898.69, 4720.50, 283.09),
    (4,  1300.00,   950.00, 4720.50, 299.25),
    (5,  1500.00,   960.00, 4720.50, 302.40),
    (6,  1700.00,  1013.07, 4720.50, 319.12),
    (7,  1850.00,  1208.09, 4720.50, 380.55),
    (8,  2030.00,  1272.12, 4720.50, 400.72),
    (9,  2330.00,  1361.08, 4720.50, 428.74),
    (10, 2760.00,  1454.79, 4720.50, 458.26),
    (11, 3190.00,  1567.21, 4720.50, 493.47),
    (12, 3620.00,  1651.16, 4720.50, 519.87),
    (13, 4050.00,  1686.12, 4720.50, 531.13),
    (14, 6000.00,  1732.03, 4720.50, 545.59),
    (15, None,     2030.03, 4720.50, 639.46),
]
RETA_TARIFA_PLANA = 80.0  # €/mes (2025/2026)
MESES_ES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
            'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']

FACTURA_CLASIFICACIONES = {
    'nacional': [
        ('sujeta_no_exenta', 'Sujeta y no exenta'),
        ('exenta', 'Exenta interior'),
        ('no_sujeta', 'No sujeta interior'),
    ],
    'ue': [
        ('servicio_ue_b2b', 'Servicio B2B no sujeto (art. 69 LIVA)'),
        ('entrega_intracom', 'Entrega intracomunitaria exenta'),
        ('servicio_ue_b2c', 'Servicio B2C con IVA español'),
        ('otra_ue', 'Otra operación UE'),
    ],
    'extraue': [
        ('exportacion_bienes', 'Exportación exenta'),
        ('servicio_fuera_tai', 'Servicio no sujeto fuera del TAI'),
        ('otra_extraue', 'Otra operación extra-UE'),
    ],
}

GASTO_ORIGENES = [
    ('interior', 'Operación interior'),
    ('ue', 'Proveedor UE'),
    ('importacion', 'Importación / aduana'),
    ('sin_iva', 'Sin IVA / exento'),
]

GASTO_TRATAMIENTOS = [
    ('interior_deducible', 'IVA interior deducible', {'interior'}),
    ('interior_no_deducible', 'IVA interior no deducible', {'interior'}),
    ('intracom_autorepercusion', 'Compra UE con autorepercusión', {'ue'}),
    ('importacion_deducible', 'IVA de importación deducible', {'importacion'}),
    ('sin_iva_exento', 'Sin IVA / exento', {'interior', 'ue', 'importacion', 'sin_iva'}),
]

CATEGORIAS = [
    ('suministros_hogar', 'Suministros hogar (30%)'),
    ('vehiculo', 'Vehículo (50% IVA)'),
    ('oficina', 'Material de oficina'),
    ('software', 'Software / suscripciones'),
    ('formacion', 'Formación'),
    ('ss', 'Cuota Seguridad Social'),
    ('seguro', 'Seguros'),
    ('alquiler', 'Alquiler local'),
    ('dietas', 'Dietas y manutención'),
    ('publicidad', 'Publicidad / marketing'),
    ('profesionales', 'Servicios profesionales'),
    ('intracomunitario', 'Compra intracomunitaria UE'),
    ('financieros', 'Gastos financieros'),
    ('otros', 'Otros'),
]

CATEGORIAS_AMORT = [
    ('equipo_informatico', 'Equipo informático'),
    ('maquinaria', 'Maquinaria'),
    ('mobiliario', 'Mobiliario'),
    ('vehiculo', 'Vehículo'),
    ('instalaciones', 'Instalaciones y obras'),
    ('aplicaciones', 'Aplicaciones informáticas'),
    ('otros', 'Otros'),
]

PRESUPUESTO_ESTADOS = {
    'borrador':  ('Borrador',  'badge-gray'),
    'enviado':   ('Enviado',   'badge-blue'),
    'aceptado':  ('Aceptado',  'badge-green'),
    'rechazado': ('Rechazado', 'badge-red'),
    'facturado': ('Facturado', 'badge-yellow'),
}

SUPPORTED_IVA_TYPES = (21.0, 10.0, 4.0)

UMBRAL_347 = 3005.06
