# Libros registro

## Obligaciones legales

Los autónomos en estimación directa simplificada están obligados a llevar tres libros registro:

1. **Libro registro de facturas emitidas**
2. **Libro registro de facturas recibidas** (gastos)
3. **Libro registro de bienes de inversión**

> **Referencia legal**: art. 68 del Reglamento del IRPF

Estos libros deben conservarse durante **4 años** (plazo general de prescripción) y estar disponibles si la AEAT los solicita.

---

## Acceder a los libros

Ve a **Informes Fiscales → Libros Registro**. Puedes filtrar por **año** y **trimestre**.

---

## Libro de facturas emitidas

Muestra todas las facturas emitidas del período con los campos obligatorios:

| Campo | Descripción |
|-------|-------------|
| Número de factura | Serie + número correlativo |
| Fecha | Fecha de emisión |
| Destinatario | Nombre del cliente |
| NIF destinatario | NIF/CIF del cliente |
| Base imponible | Importe sin IVA |
| Tipo IVA | % aplicado |
| Cuota IVA | Importe del IVA |
| Total | Base + IVA |
| Retención IRPF | Importe retenido (si aplica) |

---

## Libro de facturas recibidas

Muestra todos los gastos registrados del período:

| Campo | Descripción |
|-------|-------------|
| Nº Recepción | Número correlativo del receptor (`R{año}-{NNNN}`) |
| Nº Factura proveedor | Número de la factura recibida |
| Fecha | Fecha de la factura |
| Proveedor | Nombre del proveedor |
| NIF proveedor | NIF del proveedor |
| Base imponible | Importe sin IVA |
| Cuota IVA | Importe del IVA soportado |
| IVA deducible | Cuota deducible según categoría |
| Total | Importe total |

!!! info "Número de recepción"
    El **número de recepción** es un número correlativo que asignas tú como receptor a cada factura recibida. Es distinto del número de factura del proveedor. OpenAutonomo lo genera automáticamente con el formato `R{año}-{NNNN}` (ej: `R2026-0001`).

---

## Libro de bienes de inversión

Muestra todos los activos registrados en [Amortizaciones](amortizaciones.md):

| Campo | Descripción |
|-------|-------------|
| Descripción | Nombre del bien |
| Fecha de compra | Fecha de adquisición |
| Valor de compra | Precio de compra |
| Vida útil | Años de amortización |
| Cuota anual | Amortización anual |
| Cuota acumulada | Total amortizado hasta el período |
| Pendiente | Valor pendiente de amortizar |

---

## Exportación a Excel

Desde la vista de libros, descarga el archivo Excel completo con las tres pestañas:

- **EMITIDAS**: Libro de facturas emitidas
- **RECIBIDAS_GASTOS**: Libro de facturas recibidas
- **BIENES_INV**: Libro de bienes de inversión

El formato cumple con los requisitos de la AEAT para los libros registro obligatorios.

---

## Exportación a CSV

También puedes exportar cada libro a CSV para importarlo en otras herramientas (Excel, Google Sheets, tu gestor...).

---

## Periodicidad de consulta

Aunque los libros son anuales, te recomendamos revisarlos al final de cada trimestre antes de presentar los modelos 130 y 303. Cualquier error en facturas o gastos afecta directamente a los cálculos fiscales.
