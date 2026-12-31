"""Development helpers for checking the models from Postman. Hidden (404) in production."""
import importlib
import pkgutil

from flask import Blueprint, abort, current_app, jsonify, request
from sqlalchemy import inspect as sa_inspect

from .. import models as models_pkg
from ..extensions import db
from ..utils.model_selftest import run_all

bp = Blueprint("dev", __name__, url_prefix="/dev")


@bp.before_request
def guard():
    if current_app.config["ENV_NAME"] == "production":
        abort(404)


def _load_all_models():
    for info in pkgutil.iter_modules(models_pkg.__path__):
        importlib.import_module(f"{models_pkg.__name__}.{info.name}")


def _mappers():
    _load_all_models()
    return sorted(db.Model.registry.mappers, key=lambda m: m.local_table.name)


@bp.get("/models")
def check_models():
    """Does every model match its table in the database (same columns), and how many rows are there?"""
    inspector = sa_inspect(db.engine)
    report = []
    for mapper in _mappers():
        table = mapper.local_table
        if not inspector.has_table(table.name):
            report.append({"model": mapper.class_.__name__, "table": table.name, "ok": False, "error": "table not found"})
            continue
        db_cols = {c["name"] for c in inspector.get_columns(table.name)}
        model_cols = {c.name for c in table.columns}
        report.append({
            "model": mapper.class_.__name__, "table": table.name,
            "rows": db.session.query(mapper.class_).count(),
            "missing_in_db": sorted(model_cols - db_cols),
            "missing_in_model": sorted(db_cols - model_cols),
            "ok": model_cols == db_cols,
        })
    return jsonify(all_ok=all(r["ok"] for r in report), models=report)


@bp.get("/models/<table>")
def show_rows(table):
    """First rows of a table, read through its model (?limit=5, at most 50)."""
    limit = min(max(request.args.get("limit", 5, type=int), 1), 50)
    for mapper in _mappers():
        if mapper.local_table.name == table:
            rows = db.session.query(mapper.class_).limit(limit).all()
            return jsonify(table=table, count=len(rows), rows=[r.to_dict() for r in rows])
    abort(404)


@bp.post("/selftest")
def selftest():
    """Write test rows through the models and roll everything back. Nothing is saved."""
    _load_all_models()
    results = run_all()
    ok = all(r["ok"] for r in results)
    return jsonify(all_ok=ok, passed=sum(r["ok"] for r in results), total=len(results), results=results), (200 if ok else 500)