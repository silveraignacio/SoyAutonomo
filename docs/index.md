# OpenAutonomo — Gestión fiscal para autónomos

**OpenAutonomo** es una aplicación local para gestionar la contabilidad y las obligaciones fiscales de autónomos españoles en **estimación directa simplificada**. Sin suscripciones, sin cloud, todo en tu máquina.

Cubre el ciclo completo: emite facturas, registra gastos, calcula los modelos 130 y 303 de cada trimestre, genera los libros registro obligatorios y te avisa de los plazos fiscales.

---

## Funcionalidades principales

<div class="feature-grid" markdown>
<div class="feature-card" markdown>
<div class="icon">🧾</div>
**Facturas emitidas**

Series, numeración automática, multi-IVA, retención IRPF, PDF con tu logo, vencimiento automático.
</div>
<div class="feature-card" markdown>
<div class="icon">📥</div>
**Gastos recibidos**

14 categorías fiscales, IVA deducible, % deducible IRPF, origen fiscal, adjunta el justificante.
</div>
<div class="feature-card" markdown>
<div class="icon">📊</div>
**Modelos fiscales**

Mod. 130 (IRPF), Mod. 303 (IVA) y Mod. 347 calculados automáticamente con tus datos.
</div>
<div class="feature-card" markdown>
<div class="icon">📚</div>
**Libros registro**

Facturas emitidas, recibidas y bienes de inversión conformes a la AEAT. Exportación a Excel y CSV.
</div>
<div class="feature-card" markdown>
<div class="icon">📋</div>
**Presupuestos**

Crea presupuestos y conviértelos en factura con un clic cuando los acepten.
</div>
<div class="feature-card" markdown>
<div class="icon">📈</div>
**Panel de control**

KPIs en tiempo real: facturación, gastos, IVA pendiente, IRPF pagado, alertas de plazos.
</div>
</div>

---

## Inicio rápido

<div class="steps" markdown>
1. **Instala las dependencias**

    ```bash
    pip install -r requirements.txt
    python app.py
    ```

2. **Configura tus datos fiscales**

    Abre [http://localhost:5000](http://localhost:5000) y ve a **Configuración** para introducir tu nombre, NIF, dirección y el tipo de retención IRPF.

3. **Emite tu primera factura**

    Crea un cliente en **Clientes**, luego ve a **Facturas → Nueva factura**.
</div>

---

## Para quién es OpenAutonomo

- Autónomos persona física en **estimación directa simplificada** (facturación < 600.000 € anuales)
- Dados de alta en el **RETA** (cuota autónomos)
- Que facturen con IVA (régimen general) o estén exentos

!!! warning "Limitaciones"
    Esta app **no es válida para sociedades** (SL, SA) ni para autónomos en módulos (estimación objetiva). Si tienes dudas sobre tu régimen fiscal, consulta con un asesor.

---

## Modelos fiscales cubiertos

| Modelo | Impuesto | Periodicidad | Plazo |
|--------|----------|-------------|-------|
| **130** | IRPF — Pago fraccionado | Trimestral | Días 1-20 del mes siguiente al trimestre (T4: 1-30 enero) |
| **303** | IVA — Autoliquidación | Trimestral | Días 1-20 del mes siguiente al trimestre (T4: 1-30 enero) |
| **347** | Operaciones con terceros > 3.005,06 € | Anual | Febrero del año siguiente |

!!! info "Presentación en Hacienda"
    OpenAutonomo genera **borradores** con los datos calculados. La presentación oficial debes hacerla en la [Sede Electrónica de la AEAT](https://sede.agenciatributaria.gob.es/).
