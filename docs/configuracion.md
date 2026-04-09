# Configuración

La página de Configuración centraliza todos los ajustes de la app. Accede desde el menú lateral → **Configuración**.

---

## Datos del negocio

Estos datos aparecen en todas las facturas y son legalmente obligatorios:

| Campo | Obligatorio | Descripción |
|-------|:-----------:|-------------|
| **Nombre / Razón social** | ✓ | Tu nombre completo o razón social |
| **NIF / CIF** | ✓ | Tu número de identificación fiscal |
| **Dirección** | ✓ | Domicilio fiscal |
| **CP y Ciudad** | ✓ | Código postal y ciudad |
| **País** | — | Por defecto "España" |
| **Teléfono** | — | Teléfono de contacto |
| **Email** | — | Email que aparece en facturas |
| **IBAN** | — | Número de cuenta bancaria para facturas |
| **Epígrafe IAE** | — | Código de actividad del Mod. 036 (ej: `721 — Servicios informáticos`) |

!!! warning "Campos obligatorios"
    Si faltan los campos marcados como obligatorios, la app mostrará una advertencia en la parte superior y no podrás generar facturas válidas.

---

## Datos de actividad

| Campo | Descripción |
|-------|-------------|
| **Fecha de inicio de actividad** | Fecha del alta en Hacienda (Mod. 036). Se usa para calcular qué trimestres te corresponden en el calendario fiscal. |

---

## Configuración IRPF

| Campo | Descripción |
|-------|-------------|
| **Tipo de retención IRPF** | 15% (general), 7% (nuevo autónomo), 0% (sin retención). Se aplica por defecto al crear facturas. |
| **¿Eres nuevo autónomo?** | Indica si estás en los 3 primeros años de actividad (aplica el 7%). |

---

## Logo para facturas

Sube un logo en formato PNG o JPG (horizontal, fondo claro o transparente). Aparecerá en el encabezado de todas las facturas y presupuestos en PDF.

Si subes un nuevo logo, sustituye al anterior.

---

## Configuración de facturas

| Campo | Descripción |
|-------|-------------|
| **Serie de factura** | Letra o código de la serie por defecto (ej: `F`, `FAC`, `2026`). Se usa al crear nuevas facturas. |
| **Vencimiento por defecto (días)** | Días desde la fecha de emisión para calcular el vencimiento automáticamente. `0` = sin vencimiento automático. |
| **Pie de factura** | Texto personalizado que aparece al pie de todas las facturas PDF. Útil para condiciones de pago, datos bancarios, avisos legales... |

---

## Copia de seguridad

### Desde la interfaz

Haz clic en **Backup BD** (en la barra superior o en el botón del formulario). Se descarga el archivo `openopenautonomo_backup_{fecha}.db`.

### Manual

Copia el archivo `instance/openautonomo.db` a un lugar seguro. Es el único archivo que contiene todos tus datos.

!!! tip "Cuándo hacer backup"
    - Antes de actualizar la app
    - Al final de cada trimestre, después de presentar los modelos
    - Semanalmente si usas la app con frecuencia

---

## Guardar configuración

Haz clic en **Guardar configuración** para aplicar los cambios. Algunos cambios (logo, serie, pie de factura) solo se aplican a las nuevas facturas y presupuestos; no modifican los documentos ya emitidos.
