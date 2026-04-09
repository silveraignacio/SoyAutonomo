# Preguntas frecuentes

??? question "¿Puedo usar esta app si tengo una sociedad (SL, SA)?"
    No. OpenAutonomo está diseñada exclusivamente para **autónomos persona física** en estimación directa simplificada. Las sociedades tributan por el Impuesto de Sociedades con una estructura contable diferente.

??? question "¿Necesito conexión a internet para usar la app?"
    No. OpenAutonomo funciona completamente en local. Solo necesitas internet para:

    - Validar NIF-IVA de clientes y proveedores en [VIES](https://ec.europa.eu/taxation_customs/vies/)
    - Acceder a la Sede Electrónica de la AEAT para presentar los modelos

??? question "¿Dónde se guardan mis datos?"
    Todo se guarda en `instance/openautonomo.db`, un archivo SQLite en tu máquina. **Nadie más tiene acceso** a tus datos. No hay ningún servidor externo ni nube involucrada.

??? question "¿Cómo hago una copia de seguridad?"
    Dos opciones:

    1. Desde **Configuración → Backup BD**: descarga el archivo de base de datos
    2. Copia manualmente el archivo `instance/openautonomo.db` a un lugar seguro

??? question "¿Puedo cambiar la serie de las facturas?"
    Sí, en **Configuración → Serie de factura por defecto**. El cambio afecta a las nuevas facturas. Las facturas ya emitidas conservan su serie original.

    Si cambias la serie, la numeración de la nueva serie empieza desde 0001. Puedes tener múltiples series activas (la serie es por defecto, pero puedes cambiarla en cada factura individualmente).

??? question "Soy nuevo autónomo, ¿qué retención IRPF aplico?"
    Los primeros 3 años puedes aplicar el **7%** (en lugar del 15% general). Para activarlo:

    1. Ve a **Configuración → Configuración IRPF**
    2. Selecciona "Sí" en *¿Eres nuevo autónomo?*
    3. Elige **7%** como tipo de retención

??? question "¿La app presenta los modelos a Hacienda?"
    **No**. OpenAutonomo genera borradores con los datos calculados a partir de tus facturas y gastos. La presentación oficial debe hacerse en la [Sede Electrónica de la AEAT](https://sede.agenciatributaria.gob.es/) con certificado digital o Cl@ve.

    OpenAutonomo te ayuda a tener todos los datos organizados y calculados para que la presentación sea rápida.

??? question "¿Qué pasa si borro una factura?"
    Las facturas **no se pueden borrar**, solo **anular**. Esto es un requisito legal: la numeración de facturas debe ser correlativa y sin huecos. Una factura anulada aparece tachada en el listado pero no desaparece de los registros ni afecta a la numeración.

??? question "¿Cómo registro gastos de suministros del hogar (luz, internet)?"
    Selecciona la categoría **"Suministros hogar (30%)"** al registrar el gasto. La app calcula automáticamente que solo el 30% del IVA es deducible (según el art. 30 del Reglamento del IRPF para el espacio afecto a la actividad en el domicilio). El 30% de la base también se aplica como gasto deducible en IRPF.

??? question "¿Qué es el 5% de gastos de difícil justificación?"
    En estimación directa simplificada, además de los gastos reales puedes deducir un **5% del rendimiento neto** como gastos de difícil justificación (pequeños gastos sin justificante), con un máximo de **2.000 € anuales**. OpenAutonomo lo incluye automáticamente en el cálculo del Modelo 130.

??? question "¿Puedo facturar a clientes de la UE sin IVA?"
    Sí, si el cliente es una **empresa con NIF-IVA válido en VIES**. En ese caso la factura está exenta de IVA (art. 69 LIVA — inversión del sujeto pasivo).

    Para activar esto: crea el cliente como tipo "UE", introduce su NIF-IVA y activa la validación VIES. Al seleccionar ese cliente en una factura, el IVA se pondrá automáticamente a 0% con la clasificación correcta para el Mod. 303.

??? question "¿Cómo actualizo la app a una nueva versión?"
    ```bash
    git pull
    python app.py
    ```
    Las migraciones de base de datos se ejecutan automáticamente al arrancar. No se pierden datos.
