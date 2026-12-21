"""Runs the jobs on their schedule using APScheduler. Switched on with SCHEDULER_ENABLED=true.

Note for deployment: every gunicorn worker would start its own scheduler. The database lock in
run_job() stops duplicate runs, but the simplest setup is a single worker for the web service.
"""
import logging
import os

from apscheduler.schedulers.background import BackgroundScheduler

from . import JOBS, run_job

log = logging.getLogger(__name__)
_scheduler = None


def _run_in_context(app, name):
    with app.app_context():
        run_job(name)


def start_scheduler(app):
    """Start the scheduler once. Returns it, or None if it should not start."""
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    # Flask's debug reloader starts the app twice; only the child process should run jobs.
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return None

    scheduler = BackgroundScheduler(timezone=app.config["TIMEZONE"])
    for name, spec in JOBS.items():
        kind = "interval" if "interval" in spec else "cron"
        scheduler.add_job(
            _run_in_context, kind, args=[app, name], id=name, replace_existing=True,
            max_instances=1, coalesce=True, misfire_grace_time=300, **spec[kind])
    scheduler.start()
    _scheduler = scheduler
    log.info("Scheduler started with %d jobs", len(JOBS))
    return scheduler


def stop_scheduler():
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None


def next_runs():
    """Name -> next scheduled run time (for the /jobs endpoint)."""
    if _scheduler is None:
        return {}
    return {j.id: j.next_run_time.isoformat() if j.next_run_time else None for j in _scheduler.get_jobs()}