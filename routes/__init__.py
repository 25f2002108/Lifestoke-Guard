
from routes.auth import auth
from routes.animals import animals
from routes.health import health
from routes.admin import admin
from routes.alerts import alerts
from routes.reminders import reminders
from routes.field_reps import field_reps
from routes.field_portal import field_portal
from routes.analytics import analytics


def register_routes(app):
    app.register_blueprint(auth)
    app.register_blueprint(animals)
    app.register_blueprint(health)
    app.register_blueprint(admin)
    app.register_blueprint(alerts)
    app.register_blueprint(reminders)
    app.register_blueprint(field_reps)
    app.register_blueprint(field_portal)
    app.register_blueprint(analytics)
