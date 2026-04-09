# Clientes

## Listado de clientes

El listado muestra todos los clientes con nombre, NIF, ciudad, tipo y email. Puedes buscar por nombre o NIF.

---

## Crear / editar cliente

Ve a **Clientes → Nuevo cliente**:

| Campo | Descripción |
|-------|-------------|
| **Nombre / Razón social** | Nombre completo del cliente |
| **NIF / CIF** | Número de identificación fiscal |
| **Tipo** | Nacional, UE o Extra-UE |
| **NIF-IVA** | Número intracomunitario (ej: `FR12345678901`) — solo para clientes UE |
| **Email** | Email de contacto |
| **Dirección, CP, Ciudad, País** | Dirección fiscal completa |
| **Notas** | Observaciones internas |

---

## Tipos de cliente

El tipo determina el tratamiento fiscal de las facturas emitidas a ese cliente:

**Nacional**
: Cliente con sede en España. Las facturas llevan IVA (21%, 10% o 4%) y opcionalmente retención IRPF.

**UE (intracomunitario)**
: Empresa con sede en la UE y NIF-IVA registrado en VIES. Las facturas están **exentas de IVA** (art. 25 LIVA). Se declaran en el Mod. 303 como entregas/servicios intracomunitarios.

**Extra-UE (exportación)**
: Cliente fuera de la UE. Las facturas están **exentas de IVA** (art. 21 LIVA — exportaciones).

---

## Validación VIES

Para clientes de la UE, es obligatorio verificar que su NIF-IVA es válido antes de emitir facturas exentas.

1. Introduce el NIF-IVA del cliente (con prefijo del país, ej: `DE123456789`)
2. Activa la casilla **VIES validado** e indica la fecha de validación

Puedes validar manualmente en: [https://ec.europa.eu/taxation_customs/vies/](https://ec.europa.eu/taxation_customs/vies/)

!!! warning "Conserva la validación"
    Si la AEAT te comprueba una factura intracomunitaria exenta, deberás acreditar que el NIF-IVA del cliente era válido en la fecha de la operación. Guarda el justificante de la consulta VIES.

---

## Impacto en la facturación

Al seleccionar un cliente en una nueva factura, la app auto-configura:

- **Tipo de operación** (nacional / intracomunitaria / exportación)
- **Clasificación fiscal** para el Mod. 303
- **IVA aplicable** (o exención si procede)

Puedes sobrescribir cualquiera de estos valores en la factura individualmente.

---

## Eliminar un cliente

Un cliente solo puede eliminarse si **no tiene facturas asociadas**. Si tiene facturas, aparecerá desactivado visualmente pero sus datos históricos se conservan.
