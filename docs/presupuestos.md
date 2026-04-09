# Presupuestos

## Listado de presupuestos

El listado muestra todos los presupuestos con número, fecha, cliente, importe y estado.

---

## Crear presupuesto

Ve a **Presupuestos → Nuevo presupuesto**:

| Campo | Descripción |
|-------|-------------|
| **Cliente** | Selecciona de la lista |
| **Fecha** | Fecha de emisión del presupuesto |
| **Validez** | Días durante los que el presupuesto es válido |
| **Líneas** | Descripción, cantidad, precio, tipo IVA (igual que en facturas) |
| **Condiciones** | Condiciones de pago u otras observaciones |
| **Notas** | Notas internas (no aparecen en el PDF) |

---

## Estados del presupuesto

| Estado | Descripción |
|--------|-------------|
| **Borrador** | En preparación, no enviado |
| **Enviado** | Enviado al cliente |
| **Aceptado** | El cliente ha confirmado |
| **Rechazado** | El cliente ha declinado |

---

## PDF de presupuesto

Desde el listado o el detalle, descarga el presupuesto en PDF. El formato es similar al de las facturas pero con el encabezado "PRESUPUESTO" y la fecha de validez.

---

## Convertir presupuesto en factura

Cuando el cliente acepta, abre el presupuesto y haz clic en **Convertir en factura**:

- Se crea una nueva factura copiando todas las líneas, cliente e importes
- La factura hereda la numeración automática de la serie configurada
- El presupuesto queda vinculado a la factura resultante
- Puedes ajustar los datos de la factura antes de guardar

!!! tip
    Convertir un presupuesto en factura no cambia automáticamente el estado del presupuesto a "Aceptado". Recuerda actualizarlo manualmente si quieres tener el historial correcto.
