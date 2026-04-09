# Proveedores

## Listado de proveedores

El listado muestra todos los proveedores con nombre, NIF, ciudad, tipo y email.

---

## Crear / editar proveedor

Ve a **Proveedores → Nuevo proveedor**:

| Campo | Descripción |
|-------|-------------|
| **Nombre / Razón social** | Nombre completo del proveedor |
| **NIF / CIF** | Número de identificación fiscal |
| **Tipo** | Nacional, UE o Extra-UE |
| **NIF-IVA** | Número intracomunitario — solo para proveedores UE |
| **Email** | Email de contacto |
| **Dirección, CP, Ciudad, País** | Dirección fiscal completa |
| **Notas** | Observaciones internas |

---

## Tipos de proveedor

**Nacional**
: Proveedor en España. Sus facturas llevan IVA deducible según la categoría del gasto.

**UE (intracomunitario)**
: Proveedor en la UE con NIF-IVA. Las facturas **no llevan IVA español** — debes auto-liquidarlo mediante inversión del sujeto pasivo en el Mod. 303.

**Extra-UE**
: Proveedor fuera de la UE. Tratamiento específico según el tipo de operación (importación de bienes vs. servicios).

---

## Validación VIES

Igual que en clientes, para proveedores UE puedes verificar y registrar la validación de su NIF-IVA en [VIES](https://ec.europa.eu/taxation_customs/vies/).

---

## Integración con gastos

Al registrar un gasto, puedes seleccionar un proveedor de la lista. Esto:

- Auto-rellena el nombre y NIF del proveedor
- Sugiere el origen fiscal según el tipo del proveedor
- Permite agregar correctamente las operaciones para el **Modelo 347**

También puedes introducir el proveedor manualmente en el formulario de gasto sin que esté en la lista.

---

## Modelo 347

Los proveedores con operaciones acumuladas anuales superiores a **3.005,06 €** deben declararse en el Modelo 347. La app los identifica automáticamente. Ver [Modelo 347](modelos-fiscales/modelo-347.md).
