from .health import bp as health_bp
from .jobs import bp as jobs_bp


def register_routes(app):
    app.register_blueprint(health_bp)
    # later: auth, groups, loans, approvals ... each with its own url_prefix
    app.register_blueprint(jobs_bp)