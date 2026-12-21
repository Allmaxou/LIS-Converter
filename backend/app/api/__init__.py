"""Routes de l'API, une par domaine."""
from . import routes_config, routes_format, routes_pdf, routes_reference

routers = [routes_config.router, routes_pdf.router, routes_format.router, routes_reference.router]
