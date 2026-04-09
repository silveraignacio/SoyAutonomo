from flask import Flask

from config import SECRET_KEY
from extensions import init_db, _epigrafes_list, cfg
from services.invoice_fiscal import missing_invoice_config_fields

from blueprints import (
    dashboard, clientes, proveedores, facturas, presupuestos,
    gastos, plantillas_gasto, informes, libros, configuracion,
    reta, amortizaciones, calendario, api,
)


def create_app():
    app = Flask(__name__)
    app.secret_key = SECRET_KEY

    dashboard.register(app)
    clientes.register(app)
    proveedores.register(app)
    facturas.register(app)
    presupuestos.register(app)
    gastos.register(app)
    plantillas_gasto.register(app)
    informes.register(app)
    libros.register(app)
    configuracion.register(app)
    reta.register(app)
    amortizaciones.register(app)
    calendario.register(app)
    api.register(app)

    @app.context_processor
    def inject_template_helpers():
        config = cfg()
        missing = missing_invoice_config_fields(config)
        return {
            'has_endpoint': lambda endpoint: endpoint in app.view_functions,
            'business_setup_missing_fields': missing,
            'business_setup_incomplete': bool(missing),
            'business_setup_skipped': config.get('setup_skipped', '0') == '1',
        }

    app.jinja_env.filters['epigrafes_list'] = _epigrafes_list

    return app


app = create_app()

if __name__ == '__main__':
    init_db()
    print("\n✅  OpenAutonomo corriendo en http://localhost:5000\n")
    app.run(debug=True, port=5000)
