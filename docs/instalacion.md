# Instalación

## Requisitos

- **Python 3.9 o superior**
- **pip** (incluido con Python)
- Sistema operativo: macOS, Linux o Windows
- No se necesita ninguna base de datos externa (usa SQLite integrado)

---

## Instalación paso a paso

**1. Descarga o clona el repositorio**

```bash
git clone https://github.com/tu-usuario/openautonomo.git
cd autonomo
```

**2. Instala las dependencias**

```bash
pip install -r requirements.txt
```

Las dependencias de la app son mínimas:

| Paquete | Para qué se usa |
|---------|----------------|
| `flask` | Servidor web |
| `reportlab` | Generación de PDFs (facturas, presupuestos) |
| `openpyxl` | Exportación de libros registro a Excel |

**3. Arranca la app**

```bash
python app.py
```

**4. Abre el navegador**

Ve a [http://localhost:5000](http://localhost:5000). La primera vez se mostrará el asistente de configuración inicial.

---

## Base de datos

La base de datos se crea automáticamente en `instance/openautonomo.db` la primera vez que arrancas la app. Es un archivo **SQLite** (un único fichero portable), no necesita servidor.

```
autonomo/
└── instance/
    └── openautonomo.db    ← toda tu información está aquí
```

!!! warning "Haz copias de seguridad"
    Toda tu información (facturas, gastos, clientes, configuración) se almacena en ese único archivo. Haz backup regularmente desde **Configuración → Backup BD**, o copia el archivo manualmente.

---

## Actualización

Para actualizar a una nueva versión:

```bash
git pull
python app.py
```

Las migraciones de base de datos se ejecutan automáticamente al arrancar. **No se pierden datos**.

---

## Acceso desde otros dispositivos (red local)

Por defecto la app escucha solo en `localhost`. Para acceder desde otro dispositivo en tu red local, arranca con:

```bash
python app.py --host 0.0.0.0
```

!!! danger "No expongas la app a Internet"
    OpenAutonomo no tiene sistema de autenticación. Úsala solo en tu red local de confianza, nunca la expongas directamente a Internet.
