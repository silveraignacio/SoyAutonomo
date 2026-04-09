# Modelo 130 — IRPF trimestral

## ¿Qué es el Modelo 130?

El **Modelo 130** es el pago fraccionado trimestral del IRPF para autónomos en estimación directa (simplificada o normal). Con él se anticipa a Hacienda una parte del IRPF que se pagará en la Declaración de la Renta anual.

> **Presentación**: [Modelo 130 en la Sede Electrónica de la AEAT](https://sede.agenciatributaria.gob.es/Sede/procedimientoini/GI34.shtml)

---

## Datos acumulados desde el 1 de enero

**Importante**: el Modelo 130 trabaja con datos **acumulados desde el 1 de enero** del ejercicio, no solo del trimestre. Cada trimestre se calcula el pago total desde el inicio del año y se restan los pagos ya realizados.

---

## Casillas del Modelo 130

| Casilla | Descripción | Origen en OpenAutonomo |
|---------|-------------|-------------------|
| **01** | Ingresos computables acumulados | Suma de bases imponibles de facturas emitidas (cobradas y emitidas) |
| **02** | Gastos deducibles acumulados | Suma de gastos × % deducible IRPF + amortizaciones + 5% difícil justificación |
| **03** | Rendimiento neto (01 − 02) | Calculado |
| **04** | 20% del rendimiento neto (20% × 03) | Calculado |
| **05** | Pagos fraccionados anteriores del ejercicio | Registros manuales en Informes Fiscales |
| **07** | Retenciones soportadas acumuladas | Suma de retenciones IRPF de facturas emitidas con retención |
| **12** | Diferencia (04 − 05 − 07) | Calculado |
| **13** | Minoración (nuevos autónomos con tarifa plana) | Ajuste manual |
| **15** | Resultado negativo de periodos anteriores | Ajuste manual |
| **16** | Deducción vivienda habitual | Ajuste manual |
| **18** | Complementaria — cuota declaración anterior | Ajuste manual |
| **19** | **Resultado final a ingresar / devolver** | Calculado |

---

## 5% de gastos de difícil justificación

En estimación directa **simplificada**, la normativa permite deducir un **5% del rendimiento neto** (casilla 03) como gastos de difícil justificación, con un máximo de 2.000 € anuales. OpenAutonomo lo incluye automáticamente en el cálculo de la casilla 02.

---

## Registrar pagos anteriores

Para que el cálculo de la casilla 05 sea correcto, debes registrar los pagos fraccionados de los trimestres anteriores del mismo ejercicio.

Ve a **Informes Fiscales** y en la sección de pagos anteriores, añade la fecha y el importe de cada trimestre ya presentado.

---

## Ajustes manuales

Algunas casillas requieren ajuste manual según tu situación:

**Casilla 13 — Minoración**
: Si en el primer año estás acogido a la tarifa plana de autónomos, puedes minorar la cuota. Consúltalo con tu asesor.

**Casilla 15 — Resultados negativos**
: Si el modelo dio negativo en trimestres anteriores del mismo año.

**Casilla 16 — Deducción vivienda**
: Si tienes derecho a deducción por inversión en vivienda habitual (regímenes transitorios).

**Casilla 18 — Declaración complementaria**
: Si presentas una complementaria corrigiendo un modelo anterior.

---

## Exportación a Excel

Desde **Informes Fiscales → Modelo 130**, descarga el Excel completo con el desglose de todos los ingresos y gastos usados en el cálculo. Útil para revisar y conservar como soporte de la declaración.

---

## Ejemplo de cálculo (T2)

Supongamos que en el primer semestre del año:

- Ingresos (casilla 01): **18.000 €**
- Gastos deducibles (casilla 02): **6.000 €** + 5% difícil justificación = **6.600 €**
- Rendimiento neto (casilla 03): **11.400 €**
- 20% × 11.400 = **2.280 €** (casilla 04)
- Pago T1 ya realizado (casilla 05): **800 €**
- Retenciones soportadas T1+T2 (casilla 07): **300 €**
- **Resultado T2** = 2.280 − 800 − 300 = **1.180 €** a ingresar
