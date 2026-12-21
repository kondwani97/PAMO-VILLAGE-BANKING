from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .config import get_config
from .extensions import db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(config or get_config())

    db.init_app(app)

    from .routes import register_routes
    register_routes(app)

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify(error=e.name, message=e.description), e.code

    @app.errorhandler(Exception)
    def unexpected_error(e):
        app.logger.exception("Unhandled error")
        message = str(e) if app.debug else "Something went wrong"
        return jsonify(error="Internal Server Error", message=message), 500
    
        if app.config["SCHEDULER_ENABLED"]:
            from .jobs.scheduler import start_scheduler
            start_scheduler(app) 
              
    return app