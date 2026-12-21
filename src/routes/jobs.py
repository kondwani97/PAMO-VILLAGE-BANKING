import hmac

from flask import Blueprint, abort, current_app, jsonify, request

from ..jobs import JOBS, LAST_RUNS, run_job
from ..jobs.scheduler import next_runs

bp = Blueprint("jobs", __name__, url_prefix="/jobs")


def _allowed():
    key = current_app.config.get("JOBS_API_KEY", "")
    if key:
        return hmac.compare_digest(request.headers.get("X-Jobs-Key", ""), key)
    return current_app.config["ENV_NAME"] != "production"


@bp.before_request
def guard():
    if not _allowed():
        abort(404)


@bp.get("")
def list_jobs():
    upcoming = next_runs()
    return jsonify(jobs=[{
        "name": name,
        "description": spec["description"],
        "schedule": spec.get("interval") or spec.get("cron"),
        "next_run": upcoming.get(name),
        "last_run": LAST_RUNS.get(name),
    } for name, spec in JOBS.items()])


@bp.post("/<name>/run")
def run(name):
    if name not in JOBS:
        abort(404)
    result = run_job(name)
    return jsonify(result), (500 if result["status"] == "error" else 200)