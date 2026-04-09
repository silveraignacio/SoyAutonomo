# Primeros pasos

## 1. Asistente de configuración inicial

La primera vez que abres OpenAutonomo, aparece un asistente que te pide los datos básicos del negocio. Estos datos son **obligatorios** para emitir facturas válidas:

- Nombre / Razón social
- NIF o CIF
- Dirección completa (calle, CP, ciudad)
- País

Puedes completar el resto más adelante desde [Configuración](configuracion.md).

---

## 2. Configura tus datos fiscales

Ve a **Configuración** y revisa la sección *Configuración IRPF*:

**¿Eres nuevo autónomo?** (primeros 3 años)
: Selecciona "Sí" y elige **7% de retención**. Se aplica el año del alta y los 2 siguientes.

**Autónomo consolidado**
: Selecciona **15% de retención** (tipo general).

**Sin retención**
: Si facturas a particulares o estás exento, selecciona **0%**.

!!! tip "Retención del 7%"
    El tipo reducido del 7% solo aplica en el año de alta en Hacienda (Mod. 036) y los dos años naturales siguientes. A partir del cuarto año, debes usar el 15%.

---

## 3. Crea tu primer cliente

Ve a **Clientes → Nuevo cliente** e introduce:

- **Nombre / Razón social** y **NIF** (obligatorio para facturas a empresas)
- **Tipo de cliente**: Nacional, UE o Extra-UE (importante para el tratamiento del IVA)
- Para clientes de la UE: introduce su **NIF-IVA** (ej: `FR12345678901`)

Una vez creado, al seleccionarlo en una factura el tipo de operación se ajusta automáticamente.

---

## 4. Emite tu primera factura

Ve a **Facturas → Nueva factura**:

1. Selecciona el **cliente** del desplegable
2. Revisa la **fecha** y la **serie** (por defecto `F`)
3. Añade líneas: descripción, cantidad, precio unitario
4. Selecciona el **tipo de IVA** por línea (21%, 10%, 4% o 0%)
5. Revisa la **retención IRPF** (se aplica el valor por defecto de Configuración)
6. Haz clic en **Guardar factura**

La factura queda en estado *Emitida*. Desde el listado puedes **descargar el PDF** o cambiar el estado a *Cobrada* cuando te paguen.

---

## 5. Registra un gasto

Ve a **Gastos → Nuevo gasto**:

1. Escribe el **proveedor** (nombre y NIF) o selecciónalo de la lista de proveedores
2. Indica el **número de factura** del proveedor y la **fecha**
3. Introduce la **base imponible** y el **tipo de IVA**
4. Selecciona la **categoría** del gasto (afecta a la deducibilidad del IVA e IRPF)
5. Opcionalmente adjunta el **justificante** (PDF o imagen)
6. Guarda

!!! tip "Categorías con deducción parcial"
    Los gastos de **vehículo** (50% IVA deducible) y **suministros del hogar** (30%) tienen deducción parcial automática. No necesitas calcularla manualmente.

---

## 6. Consulta tu situación fiscal

- **Panel de control**: KPIs en tiempo real y estimación del trimestre actual (Mod. 130 y 303)
- **Informes Fiscales**: Mod. 130 y 303 completos para cualquier trimestre
- **Libros registro**: Vista y exportación de los libros obligatorios

Una vez que tengas facturas y gastos del trimestre, puedes ir a **Informes → Modelo 130** o **Modelo 303** para ver los borradores listos para presentar en la AEAT.
