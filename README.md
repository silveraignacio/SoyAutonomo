# Autónomo App

Aplicación de gestión fiscal para autónomos españoles en **estimación directa simplificada**. Local, sin suscripciones, sin cloud. Todo en tu máquina.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0%2B-black?logo=flask)
![SQLite](https://img.shields.io/badge/SQLite-local-green?logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Capturas

> Panel de control con KPIs fiscales, alertas de plazos y gráfico de categorías de gasto.

---

## Funcionalidades

### Facturación
- **Facturas emitidas** — series, numeración automática, multi-IVA (21%/10%/4%/0%), retención IRPF (15%/7%/0%), vencimiento automático
- **Presupuestos** — conversión a factura con un clic
- **Facturas rectificativas** — vinculadas a la original, con motivo y método
- **PDF de facturas y presupuestos** — con logo, IBAN, pie personalizado y menciones legales automáticas
- **Tipos de operación** — nacional, intracomunitaria UE (exenta), exportación extra-UE

### Gastos
- **14 categorías de gasto** con deducibilidad de IVA automática (vehículo 50%, suministros hogar 30%...)
- **Adjuntos** — foto o PDF del justificante por gasto
- **Plantillas de gasto recurrente** — mensual, trimestral o anual; crea el gasto del período con un clic
- **Número de recepción** automático (formato `R{año}-{NNNN}`, obligatorio en libros registro)
- **Bienes de inversión** con amortización anual automática

### Clientes y Proveedores
- CRUD completo con tipos nacional / UE / extra-UE
- Validación VIES para NIF-IVA intracomunitarios
- Autocompletado en facturas y gastos

### Modelos fiscales

| Modelo | Descripción | Periodicidad |
|--------|-------------|-------------|
| **130** | Pago fraccionado IRPF (estimación directa simplificada) | Trimestral |
| **303** | Autoliquidación IVA | Trimestral |
| **347** | Operaciones con terceros > 3.005,06 € | Anual |

- Datos calculados automáticamente a partir de facturas y gastos
- Casillas del Mod. 130 desglosadas (01–19), incluyendo el 5% de difícil justificación
- IVA desglosado por tipo impositivo para el Mod. 303

### Libros registro
- Libro de facturas emitidas
- Libro de facturas recibidas (gastos)
- Libro de bienes de inversión
- Exportación a **Excel** y **CSV** (formato compatible con los requisitos AEAT, art. 68 RIRPF)

### Dashboard y calendario
- KPIs en tiempo real: facturación, gastos deducibles, IVA pendiente, pendiente de cobro
- Estimación fiscal del trimestre actual (Mod. 130 y 303)
- Gráfico de gastos por categoría
- **Alertas de plazos fiscales** con días restantes
- Calendario de obligaciones fiscales con estado (pendiente / presentado)

---

## Instalación

### Requisitos
- Python 3.9+

### Pasos

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/openautonomo.git
cd autonomo

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Arrancar
python app.py
```

Abre **http://localhost:5000** en el navegador. La primera vez aparece el asistente de configuración inicial.

La base de datos SQLite se crea automáticamente en `instance/openautonomo.db`.

---

## Documentación

La documentación completa está integrada en la propia app en **http://localhost:5000/manual/** e incluye:

- Guía de primeros pasos
- Explicación de cada sección
- Cómo rellenar los modelos fiscales
- Glosario de términos fiscales
- Preguntas frecuentes
- Referencias a la AEAT / Hacienda

Para regenerar la documentación (si modificas los ficheros en `docs/`):

```bash
pip install -r docs-requirements.txt
mkdocs build
```

---

## Estructura del proyecto

```
autonomo/
├── app.py                  # Factory create_app() + arranque (~50 líneas)
├── config.py               # DB path, SECRET_KEY
├── extensions.py           # get_db(), cfg(), init_db(), filtro Jinja
├── constants.py            # Constantes compartidas (CATEGORIAS, RETA_TRAMOS, …)
├── utils.py                # Funciones puras: round2, to_float, clean_text, …
│
├── services/               # Lógica de negocio (sin Flask, reciben `con` como arg)
│   ├── invoice_lines.py    # Parseo y totales de líneas de factura
│   ├── invoice_fiscal.py   # Clasificación fiscal, validaciones, rectificativas
│   ├── expense_fiscal.py   # Normalización fiscal de gastos
│   ├── payments.py         # Cobros, estado de factura, enrich
│   ├── fiscal_calendar.py  # Obligaciones fiscales, alertas
│   ├── fiscal_reports.py   # Modelo 303, 130, datos trimestrales/anuales
│   ├── reta.py             # Tramos RETA, estimación cuota
│   ├── amortization.py     # Cuota anual de amortización
│   ├── uploads.py          # Subida de archivos (logo, adjuntos)
│   └── numbering.py        # Numeración facturas/presupuestos/recepciones
│
├── blueprints/             # Rutas Flask (thin wrappers sobre services)
│   ├── api.py              # 4 rutas JSON
│   ├── clientes.py         # 4 rutas CRUD
│   ├── proveedores.py      # 4 rutas CRUD
│   ├── facturas.py         # 9 rutas (CRUD + cobros + PDF)
│   ├── presupuestos.py     # 8 rutas (CRUD + PDF + convertir)
│   ├── gastos.py           # 4 rutas CRUD
│   ├── plantillas_gasto.py # 5 rutas
│   ├── informes.py         # 5 rutas (303/130/excel/csv)
│   ├── libros.py           # 4 rutas (libros registro + modelo 347)
│   ├── configuracion.py    # 6 rutas (config, setup, backup, manual)
│   ├── reta.py             # 3 rutas
│   ├── amortizaciones.py   # 4 rutas
│   ├── calendario.py       # 2 rutas
│   └── dashboard.py        # 1 ruta (/)
│
├── pdf_gen.py              # Generación de PDFs (facturas, presupuestos)
├── libros_excel_gen.py     # Exportación libros registro a Excel
├── excel_gen.py            # Exportación informes fiscales a Excel
├── requirements.txt        # flask, reportlab, openpyxl
├── docs-requirements.txt   # mkdocs, mkdocs-material
├── mkdocs.yml              # Configuración documentación
├── docs/                   # Fuentes de la documentación
├── instance/
│   └── openautonomo.db     # Base de datos SQLite (se crea al arrancar)
├── static/
│   ├── css/
│   ├── manual/             # Documentación compilada (servida en /manual/)
│   └── uploads/            # Adjuntos (logos, justificantes de gastos)
└── templates/              # 25 templates Jinja2
```

---

## Notas fiscales importantes

- **Esta app es para autónomos persona física** en estimación directa simplificada. No es válida para sociedades (SL/SA) ni para módulos.
- **Modelo 130**: los datos son acumulados desde el 1 de enero. Hay que restar los pagos de trimestres anteriores (casilla 05).
- **Facturas UE**: verifica el NIF-IVA en [VIES](https://ec.europa.eu/taxation_customs/vies/) antes de emitir sin IVA.
- **Borradores**: los modelos que genera la app son borradores. La presentación oficial se hace en la [Sede Electrónica de la AEAT](https://sede.agenciatributaria.gob.es/).
- **Backup**: toda la información está en `instance/openautonomo.db`. Descárgalo regularmente desde Configuración → Backup BD.

---

## Dependencias

| Paquete | Versión | Uso |
|---------|---------|-----|
| Flask | ≥ 3.0 | Servidor web |
| ReportLab | ≥ 4.0 | Generación de PDFs |
| openpyxl | ≥ 3.1 | Exportación a Excel |
| Pillow | — | Procesado de logos en PDF |

---

## Licencia

MIT — libre para uso personal y comercial.
