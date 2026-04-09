# Modelo 303 — IVA trimestral

## ¿Qué es el Modelo 303?

El **Modelo 303** es la autoliquidación trimestral del IVA. En él se declara el IVA cobrado a los clientes (repercutido) y el IVA pagado en las compras (soportado). La diferencia es lo que se ingresa a Hacienda o lo que se compensa.

> **Presentación**: [Modelo 303 en la Sede Electrónica de la AEAT](https://sede.agenciatributaria.gob.es/Sede/procedimientoini/GI34.shtml)

---

## IVA repercutido

El IVA repercutido proviene de las **facturas emitidas** del trimestre. Se desglosa por tipo impositivo:

| Tipo | Base imponible | Cuota IVA |
|------|---------------|-----------|
| 21% | Suma de bases de facturas al 21% | Base × 21% |
| 10% | Suma de bases de facturas al 10% | Base × 10% |
| 4% | Suma de bases de facturas al 4% | Base × 4% |

Las facturas exentas (intracomunitarias, exportaciones) no generan IVA repercutido pero sí se informan en otras casillas.

---

## IVA soportado deducible

El IVA soportado proviene de los **gastos registrados** del trimestre. Solo se deduce el IVA de gastos afectos a la actividad. Para categorías con deducción parcial:

| Categoría | % IVA deducible |
|-----------|:--------------:|
| Vehículo | 50% |
| Suministros hogar | 30% |
| Resto | 100% |

La app calcula la cuota de IVA deducible automáticamente para cada gasto.

---

## Operaciones intracomunitarias

### Prestación de servicios a empresas UE (ventas)

Las facturas a clientes de la UE están **exentas de IVA** (art. 69 LIVA). Se informan en la casilla de servicios prestados, pero no generan cuota.

### Adquisición intracomunitaria de servicios (compras)

Cuando recibes una factura de un proveedor UE sin IVA, debes aplicar la **inversión del sujeto pasivo**: tú declaras tanto el IVA repercutido como el IVA soportado (se neutralizan). Registra el gasto con origen "UE intracomunitaria" y la app lo incluye en las casillas correctas del 303.

---

## Resultado

```
Resultado 303 = IVA repercutido total − IVA soportado deducible total
```

- **Positivo**: a ingresar en Hacienda
- **Negativo**: a compensar en el siguiente trimestre (o solicitar devolución en el T4)

---

## Prorrata

Si realizas simultáneamente operaciones con derecho a deducción (sujetas a IVA) y sin derecho (exentas), debes aplicar la **regla de prorrata** para calcular el porcentaje de IVA soportado deducible.

Configura el porcentaje de prorrata en **Configuración** si tu actividad lo requiere. La app aplicará ese porcentaje al IVA soportado.

---

## Exportación a Excel

Desde **Informes Fiscales → Modelo 303**, descarga el Excel con el desglose completo: facturas por tipo de IVA, gastos con IVA deducible y el resultado final.

---

## Declaración anual — Modelo 390

El **Modelo 390** es el resumen anual del IVA (suma de los 4 trimestres). OpenAutonomo no genera el 390 directamente, pero los datos necesarios están en la exportación Excel del Mod. 303 de los 4 trimestres.
