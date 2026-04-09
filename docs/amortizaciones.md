# Amortizaciones

## ¿Qué son las amortizaciones?

Cuando compras un bien con vida útil superior a un año (un ordenador, una impresora, mobiliario de oficina...), no puedes deducir el coste íntegro en el año de compra. En su lugar, deduces una parte cada año a lo largo de su vida útil. A esto se llama **amortización**.

Los bienes de inversión se registran en el [libro de bienes de inversión](libros-registro.md), obligatorio para autónomos en estimación directa.

> **Referencia legal**: art. 30 del Reglamento del IRPF (tabla simplificada de amortización) — [AEAT](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2024/capitulo-07-rendimientos-actividades/estimacion-directa-simplificada.html)

---

## Tabla de bienes

Ve a **Amortizaciones** para ver todos los bienes de inversión registrados:

- Descripción del bien
- Categoría y porcentaje de amortización anual
- Fecha de compra y valor de compra
- Cuota anual calculada
- Importe pendiente de amortizar

---

## Registrar un bien

Ve a **Amortizaciones → Nuevo bien**:

| Campo | Descripción |
|-------|-------------|
| **Descripción** | Nombre del bien (ej: "MacBook Pro 14"") |
| **Categoría** | Tipo de activo (determina el % de amortización por defecto) |
| **Fecha de compra** | Fecha de la factura de compra |
| **Valor de compra** | Precio total del bien (con IVA no deducible, sin IVA deducible) |
| **Vida útil (años)** | Número de años de amortización |
| **Cuota anual** | Se calcula automáticamente; puedes sobreescribirla |
| **Adjunto** | Factura de compra |

---

## Categorías y porcentajes

Porcentajes de la tabla simplificada del art. 30 RIRPF:

| Categoría | % anual máximo | Años mínimos |
|-----------|:--------------:|:------------:|
| Equipo informático | 25% | 4 |
| Maquinaria | 12% | 8 |
| Mobiliario y enseres | 10% | 10 |
| Vehículos | 16% | 6 |
| Instalaciones | 10% | 10 |
| Aplicaciones informáticas | 33% | 3 |
| Otros elementos | 10% | 10 |

!!! tip "Amortización acelerada"
    En estimación directa simplificada puedes aplicar el doble del porcentaje máximo de la tabla. Consulta con tu asesor si te conviene.

---

## Cálculo automático

```
cuota_anual = valor_compra / vida_util_anos
```

**Prorrateo del primer y último año**: Si el bien se compra a mitad del año, la cuota del primer año se prorratea por los meses restantes del ejercicio. La app calcula esto automáticamente.

---

## Impacto fiscal

La suma de las cuotas anuales de todos los bienes activos se incluye en los **gastos deducibles del Modelo 130** (casilla 02). También aparece en el libro de bienes de inversión, que es obligatorio conservar.

---

## ¿Cuándo activar como bien de inversión?

Al registrar un gasto, si el importe supera **300 €** y el bien tiene vida útil superior a un año, marca la casilla **Bien de inversión**. El gasto no se deducirá directamente; deberás ir a Amortizaciones y registrar el bien.

Umbral de minimis: para bienes de escaso valor (< 300 €) puedes deducirlos directamente como gasto, sin amortizar.
