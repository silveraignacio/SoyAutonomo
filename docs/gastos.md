# Gastos recibidos

## Listado de gastos

El listado muestra todos los gastos del año seleccionado con totales por categoría y el IVA soportado deducible acumulado.

---

## Registrar un gasto

Ve a **Gastos → Nuevo gasto**:

| Campo | Descripción |
|-------|-------------|
| **Proveedor** | Nombre (selecciona de la lista o escribe manualmente) |
| **NIF proveedor** | NIF del proveedor (requerido para el Mod. 347 y libros registro) |
| **Número de factura** | El número de la factura que te ha emitido el proveedor |
| **Fecha** | Fecha de la factura recibida |
| **Concepto** | Descripción del gasto |
| **Base imponible** | Importe sin IVA |
| **Tipo IVA** | 21%, 10%, 4% o 0% |
| **Categoría** | Tipo de gasto (ver tabla abajo) |
| **Origen fiscal** | Interior, UE, extra-UE o sin IVA |
| **% Deducible IRPF** | Porcentaje deducible (por defecto 100%) |
| **Adjunto** | Foto o PDF del justificante |

---

## Categorías de gasto

La categoría determina la deducibilidad del IVA y el tratamiento en los libros registro.

| Categoría | IVA deducible | Notas |
|-----------|:-------------:|-------|
| **Suministros hogar (30%)** | 30% | Electricidad, agua, internet domésticos (art. 30 RIRPF) |
| **Vehículo (50%)** | 50% | Combustible, reparaciones, seguro del coche |
| **Oficina / material** | 100% | Material de oficina, equipamiento |
| **Software / servicios digitales** | 100% | Suscripciones, dominios, hosting |
| **Formación** | 100% | Cursos, libros profesionales |
| **Seg. Social (RETA)** | — | Cuota autónomos (no lleva IVA) |
| **Seguros** | 100% | Seguros de actividad, responsabilidad civil |
| **Alquiler** | 100% | Alquiler de oficina o local |
| **Dietas y desplazamientos** | 100% | Con límites legales |
| **Publicidad / marketing** | 100% | Publicidad, diseño, eventos |
| **Servicios profesionales** | 100% | Gestoría, asesoría, abogados |
| **Intracomunitario (UE)** | 100%\* | Compras a proveedores UE (inversión SP) |
| **Gastos financieros** | — | Comisiones bancarias, intereses |
| **Otros** | 100% | Gastos no clasificados |

\* En compras intracomunitarias, tú mismo declaras el IVA (inversión del sujeto pasivo). El IVA soportado e repercutido se neutralizan en el Mod. 303.

---

## IVA deducible

El campo **Cuota IVA deducible** se calcula automáticamente según la categoría:

```
cuota_iva = base_imponible × tipo_iva%
cuota_iva_deducible = cuota_iva × porcentaje_deduccion_categoria
```

Para categorías de deducción parcial (vehículo al 50%, suministros al 30%), el cálculo es automático. No necesitas ajustarlo manualmente.

Este valor fluye al **Modelo 303** como IVA soportado deducible.

---

## Porcentaje deducible IRPF

El campo **% Deducible IRPF** (por defecto 100%) permite indicar qué porcentaje de la base imponible es deducible como gasto de la actividad.

Úsalo cuando un gasto es parcialmente personal y parcialmente profesional (distinto a las categorías con deducción fija de IVA).

Este valor fluye al **Modelo 130** como gasto deducible.

---

## Origen fiscal

| Origen | Descripción |
|--------|-------------|
| **Interior** | Proveedor en España |
| **UE intracomunitaria** | Proveedor en país de la UE con NIF-IVA |
| **Extra-UE** | Proveedor fuera de la UE |
| **Sin IVA** | Operación sin IVA (ej: seguros, cuota RETA) |

El origen afecta al tratamiento en el **Modelo 303** y a los libros registro.

---

## Adjuntos

Puedes adjuntar el justificante de cada gasto (PDF, JPG o PNG). Los archivos se guardan en `static/uploads/gastos/`.

!!! tip "Guarda siempre el justificante"
    Para deducir el IVA es obligatorio disponer de factura. Para deducir el gasto en IRPF es obligatorio conservar el justificante. La AEAT puede pedirte estos documentos en una comprobación.

---

## Bienes de inversión

Si el gasto corresponde a un bien con vida útil superior a un año y valor superior a **300 €** (equipos informáticos, maquinaria, mobiliario...), marca la casilla **Bien de inversión**.

Estos bienes no se deducen en el año de compra, sino que se **amortizan** a lo largo de su vida útil. Ver [Amortizaciones](amortizaciones.md).

---

## Número de recepción

Cada gasto tiene asignado automáticamente un **número de recepción** (`R{año}-{NNNN}`, ej: `R2026-0001`). Es el número correlativo del receptor, distinto del número de factura del proveedor, requerido en el libro de facturas recibidas (art. 64 RIVA).
