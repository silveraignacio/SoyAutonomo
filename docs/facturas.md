# Facturas emitidas

## Listado de facturas

El listado muestra todas las facturas del año seleccionado con:

- **Número**: serie + año + correlativo (ej: `F-2026-0001`)
- **Fecha** de emisión y **vencimiento**
- **Cliente** y su NIF
- **Base imponible**, **IVA**, **IRPF** y **total**
- **Estado**: Emitida, Cobrada, Vencida, Anulada

Puedes filtrar por año y buscar por número, cliente o NIF.

---

## Crear factura

Ve a **Facturas → Nueva factura** y rellena:

| Campo | Descripción |
|-------|-------------|
| **Cliente** | Selecciona de la lista o introduce los datos manualmente |
| **Fecha** | Fecha de emisión (auto-rellena el vencimiento según configuración) |
| **Vencimiento** | Se calcula automáticamente (días configurables en Ajustes) |
| **Serie** | Letra o código de la serie (por defecto la configurada en Ajustes) |
| **Concepto general** | Descripción global de la factura |
| **Líneas** | Una o varias líneas con descripción, cantidad, precio unitario |

---

## Numeración y series

Cada factura tiene un número único con el formato `{SERIE}-{AÑO}-{NNN}`:

- `F-2026-0001` — Primera factura de la serie F en 2026
- `FAC-2026-0042` — Factura 42 de la serie FAC

La numeración es **correlativa y sin huecos** dentro de cada serie y año, tal como exige el [Reglamento de Facturación (RD 1619/2012)](https://www.boe.es/buscar/act.php?id=BOE-A-2012-14696).

!!! tip "Series múltiples"
    Puedes usar series distintas para diferentes tipos de operaciones (ej: `F` para nacional, `EU` para intracomunitarias). La serie por defecto se configura en [Configuración](configuracion.md).

!!! warning "No borres facturas"
    Las facturas no se eliminan, se **anulan** (estado "Anulada"). Esto mantiene la integridad de la numeración correlativa, que es un requisito legal.

---

## Tipos de IVA

| Tipo | % | Cuándo aplicar |
|------|---|----------------|
| **General** | 21% | La mayoría de servicios y bienes |
| **Reducido** | 10% | Alimentos, transporte, hostelería, vivienda... |
| **Superreducido** | 4% | Pan, leche, medicamentos, libros... |
| **Exento** | 0% | Servicios médicos, educación, servicios financieros... |

Cada línea de factura puede tener un tipo de IVA diferente. El total de IVA se desglosará en el PDF.

---

## Retención IRPF

La retención IRPF se aplica a facturas de **servicios profesionales**:

- **15%** — Tipo general
- **7%** — Nuevos autónomos (año de alta y los 2 siguientes)
- **0%** — Sin retención (facturas a particulares, exportaciones, etc.)

El valor por defecto se configura en [Configuración](configuracion.md) y puedes cambiarlo en cada factura individualmente.

!!! info "¿Cuándo aplica la retención?"
    Solo en facturas a **empresas y profesionales** que actúen como pagadores (autónomos, SLs, SAus...). No aplica a particulares ni a exportaciones fuera de España.

---

## Tipos de operación

El tipo de operación se auto-asigna según el cliente seleccionado, pero puedes cambiarlo:

**Nacional**
: Factura a cliente en España. Se aplica IVA + retención IRPF (si aplica).

**Intracomunitaria (UE)**
: Factura a empresa en la UE con NIF-IVA válido. **Exenta de IVA** (inversión del sujeto pasivo). Requiere NIF-IVA validado en VIES.

**Exportación (extra-UE)**
: Factura a cliente fuera de la UE. **Exenta de IVA**.

---

## Clasificación fiscal

La clasificación fiscal determina cómo fluye la factura al Modelo 303:

| Clasificación | Uso |
|---------------|-----|
| `sujeta_no_exenta` | Operaciones con IVA repercutido (nacional) |
| `servicio_ue_b2b` | Servicios a empresas UE (exenta, art. 69 LIVA) |
| `servicio_fuera_tai` | Servicios fuera del TAI (exenta, art. 69 LIVA) |
| `entrega_intra_exenta` | Entregas intracomunitarias de bienes |

---

## Facturas rectificativas

Cuando necesites corregir una factura ya emitida:

1. Abre la factura original
2. Haz clic en **Crear rectificativa**
3. Indica el **motivo** y el **método** (sustitución o diferencia)
4. La rectificativa queda vinculada a la original y se refleja en los libros registro

!!! warning "No modifiques facturas cobradas"
    Una vez cobrada una factura, emite una rectificativa en lugar de editarla. Modificar facturas ya presentadas puede causar discrepancias con los modelos tributarios.

---

## Estados y cobros

| Estado | Descripción |
|--------|-------------|
| **Emitida** | Enviada al cliente, pendiente de pago |
| **Cobrada** | Pagada total o parcialmente |
| **Vencida** | Superada la fecha de vencimiento sin cobrar |
| **Anulada** | Anulada (no se elimina) |

Para registrar un cobro parcial o total, abre la factura y usa la sección **Cobros** para añadir pagos con fecha e importe.

---

## Vencimiento automático

Si configuras los **días de vencimiento** en Configuración (por defecto 30 días), al crear una factura el campo vencimiento se calcula automáticamente. También se puede editar manualmente.

---

## PDF de factura

Desde el listado o el detalle de la factura, haz clic en **PDF** para descargar la factura en formato PDF. Incluye:

- Datos del emisor (con logo si está configurado)
- Datos del cliente
- Líneas de la factura con IVA desglosado
- Retención IRPF (si aplica)
- IBAN bancario (si está configurado)
- Texto de pie de factura personalizado

---

## Conversión desde presupuesto

Cuando un cliente acepta un presupuesto, puedes convertirlo en factura directamente desde la vista del presupuesto. Ver [Presupuestos](presupuestos.md).
