from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from ..extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    """Is the app running?"""
    return jsonify(status="ok", environment=current_app.config["ENV_NAME"])


@bp.get("/health/db")
def health_db():
    """Can the app reach the database?"""
    try:
        db.session.execute(text("SELECT 1"))
        body = {"database": "ok"}
        if current_app.debug:  # extra detail only while developing
            body["name"] = db.session.execute(text("SELECT current_database()")).scalar()
            body["tables"] = db.session.execute(
                text("SELECT count(*) FROM pg_tables WHERE schemaname = 'public'")).scalar()
        return jsonify(body)
    except Exception:
        current_app.logger.exception("Database health check failed")
        return jsonify(database="unreachable"), 503