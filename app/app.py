import copy
import itertools
import json
import logging

from celery import group
from celery.result import AsyncResult
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from celery_app import celery
from tasks import run_simulation


class Base(DeclarativeBase):
    pass


app = Flask(__name__)
CORS(app, origins=["http://localhost:3030"])

db = SQLAlchemy(model_class=Base)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
db.init_app(app)

logging.basicConfig(level=logging.INFO)

simulations_submitted = Counter(
    'simulations_submitted_total',
    'Total number of simulation jobs submitted',
)
simulations_completed = Counter(
    'simulations_completed_total',
    'Total simulations completed by status',
    ['status'],
)
simulation_duration = Histogram(
    'simulation_duration_seconds',
    'Wall-clock time to complete a simulation',
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0],
)
campaigns_submitted = Counter(
    'campaigns_submitted_total',
    'Total number of simulation campaigns submitted',
)
campaign_size = Histogram(
    'campaign_size_jobs',
    'Number of jobs per campaign',
    buckets=[1, 2, 5, 10, 25, 50, 100],
)

# Tracks which job IDs have already had their completion metrics recorded
# so polling the status endpoint multiple times doesn't double-count.
_recorded_jobs: set[str] = set()


class Simulation(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[str]


class Campaign(db.Model):
    id: Mapped[str] = mapped_column(primary_key=True)  # Celery GroupResult ID
    jobs: Mapped[str]  # JSON: [{job_id, params}]


with app.app_context():
    db.create_all()


def _set_nested(d: dict, dotted_path: str, value):
    """Set a value in a nested dict using a dot-separated path."""
    keys = dotted_path.split('.')
    for key in keys[:-1]:
        d = d[key]
    d[keys[-1]] = value


def _expand_sweep(base: dict, sweep: dict) -> list[tuple[dict, dict]]:
    """
    Expand a parameter sweep into individual simulation configs.
    Multiple sweep keys produce a Cartesian product.
    Returns list of (init_config, params_used) tuples.
    """
    if not sweep:
        return [(copy.deepcopy(base), {})]

    keys = list(sweep.keys())
    value_lists = [sweep[k] for k in keys]

    results = []
    for combo in itertools.product(*value_lists):
        config = copy.deepcopy(base)
        params = {}
        for key, value in zip(keys, combo):
            _set_nested(config, key, value)
            params[key] = value
        results.append((config, params))

    return results


@app.get("/")
def health():
    return "<p>Sedaro Nano API - running!</p>"


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/simulation")
def get_data():
    simulation: Simulation = Simulation.query.order_by(Simulation.id.desc()).first()
    return simulation.data if simulation else []


@app.post("/simulation")
def simulate():
    init: dict = request.json
    for key in init.keys():
        init[key]["time"] = 0
        init[key]["timeStep"] = 0.01

    simulations_submitted.inc()
    task = run_simulation.delay(init)
    logging.info(f"Simulation job submitted: {task.id}")

    return jsonify({"job_id": task.id}), 202


@app.get("/simulation/status/<job_id>")
def simulation_status(job_id):
    result = AsyncResult(job_id, app=celery)
    response = {"job_id": job_id, "status": result.state}

    if result.state == "SUCCESS":
        response["result"] = result.result
        if job_id not in _recorded_jobs:
            _recorded_jobs.add(job_id)
            simulation_duration.observe(result.result.get('duration', 0))
            simulations_completed.labels(status='success').inc()
    elif result.state == "FAILURE":
        response["error"] = str(result.result)
        if job_id not in _recorded_jobs:
            _recorded_jobs.add(job_id)
            simulations_completed.labels(status='failure').inc()

    return jsonify(response)


@app.post("/campaign")
def create_campaign():
    """
    Submit a batch of simulations as a parameter sweep.

    Body:
    {
        "base": { "Body1": {...}, "Body2": {...} },
        "sweep": { "Body2.velocity.y": [0.10, 0.11, 0.12, 0.13] }
    }

    Multiple sweep keys produce a Cartesian product of all combinations.
    Returns a campaign_id to track overall progress.
    """
    body = request.json
    base: dict = body["base"]
    sweep: dict = body.get("sweep", {})

    configs = _expand_sweep(base, sweep)

    for config, _ in configs:
        for agent_key in config:
            config[agent_key]["time"] = 0
            config[agent_key]["timeStep"] = 0.01

    task_group = group(run_simulation.s(config) for config, _ in configs)
    group_result = task_group.apply_async()
    group_result.save()

    job_meta = [
        {"job_id": result.id, "params": params}
        for result, (_, params) in zip(group_result.results, configs)
    ]

    campaign = Campaign(id=group_result.id, jobs=json.dumps(job_meta))
    db.session.add(campaign)
    db.session.commit()

    campaigns_submitted.inc()
    campaign_size.observe(len(configs))
    logging.info(f"Campaign submitted: {group_result.id} ({len(configs)} jobs)")

    return jsonify({"campaign_id": group_result.id, "jobs": len(configs)}), 202


@app.get("/campaign/<campaign_id>/status")
def campaign_status(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return jsonify({"error": "Campaign not found"}), 404

    job_meta = json.loads(campaign.jobs)

    completed = 0
    failed = 0
    jobs = []
    for meta in job_meta:
        result = AsyncResult(meta["job_id"], app=celery)
        status = result.state
        if status == "SUCCESS":
            completed += 1
        elif status == "FAILURE":
            failed += 1
        jobs.append({
            "job_id": meta["job_id"],
            "params": meta["params"],
            "status": status,
        })

    total = len(job_meta)
    return jsonify({
        "campaign_id": campaign_id,
        "total": total,
        "completed": completed,
        "failed": failed,
        "pending": total - completed - failed,
        "jobs": jobs,
    })
