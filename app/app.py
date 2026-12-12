import os
import re
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, abort, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

import db
from features import extract_features
from site_check import check_site

MODEL_PATH = Path(os.getenv(
    "MODEL_PATH", Path(__file__).resolve().parent.parent / "ml" / "model.pkl"
))

bundle = joblib.load(MODEL_PATH)
model = bundle["model"]
FEATURES = bundle["features"]
MODEL_RUN_ID = bundle["run_id"]
MODEL_NAME = bundle["name"]
DOMAIN_PATTERN = re.compile(r"^[a-z0-9.-]{1,253}$")

app = Flask(__name__)
app.json.ensure_ascii = False
app.json.sort_keys = False


def serialize(row):
    data = dict(row)
    for key, value in data.items():
        if hasattr(value, "isoformat"):
            data[key] = value.isoformat()
    if data.get("probability") is not None:
        data["probability"] = round(data["probability"], 4)
    return data


@app.errorhandler(HTTPException)
def handle_error(error):
    return jsonify({"error": error.description, "status": error.code}), error.code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/v1/health")
def health():
    db.ping()
    return jsonify({"status": "ok", "model": MODEL_NAME, "model_run_id": MODEL_RUN_ID})


@app.post("/api/v1/predictions")
def create_prediction():
    data = request.get_json(silent=True) or {}
    url = data.get("url")

    if not isinstance(url, str) or not url.strip():
        abort(400, description="url alanı zorunlu")
    url = url.strip()
    if len(url) > 2048:
        abort(400, description="url en fazla 2048 karakter olabilir")
    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    feats = extract_features(url)
    X = pd.DataFrame([feats])[FEATURES]
    probability = float(model.predict_proba(X)[0][1])
    label = "phishing" if probability >= 0.5 else "legitimate"

    site = check_site(url)
    lookalike_of = site["lookalike"]["domain"] if site["lookalike"] else None

    row = db.insert_prediction(url, MODEL_RUN_ID, label, probability,
                               site["domain"] or None, lookalike_of)
    return jsonify({**serialize(row), "model": MODEL_NAME, "features": feats,
                    "site": site}), 201


@app.get("/api/v1/predictions")
def list_predictions():
    limit = min(max(request.args.get("limit", 20, type=int), 1), 200)
    source = request.args.get("source")
    if source not in (None, "live", "test"):
        abort(400, description="source 'live' ya da 'test' olmalı")
    return jsonify([serialize(r) for r in db.list_predictions(limit, source)])


@app.get("/api/v1/predictions/<int:prediction_id>")
def get_prediction(prediction_id):
    row = db.get_prediction(prediction_id)
    if row is None:
        abort(404, description="tahmin bulunamadı")
    return jsonify(serialize(row))


@app.patch("/api/v1/predictions/<int:prediction_id>/feedback")
def give_feedback(prediction_id):
    data = request.get_json(silent=True) or {}
    feedback = data.get("feedback")
    if feedback not in ("correct", "incorrect"):
        abort(400, description="feedback 'correct' ya da 'incorrect' olmalı")

    row = db.set_feedback(prediction_id, feedback)
    if row is None:
        abort(404, description="tahmin bulunamadı")
    return jsonify(serialize(row))


@app.get("/api/v1/models")
def list_models():
    return jsonify({
        "active_model": MODEL_NAME,
        "active_model_run_id": MODEL_RUN_ID,
        "runs": [serialize(r) for r in db.list_model_runs()],
    })


@app.get("/api/v1/stats")
def stats():
    return jsonify(db.get_stats(MODEL_RUN_ID))


def clean_domain(domain):
    domain = domain.strip().lower()
    if domain.startswith("www."):
        domain = domain[4:]
    if not DOMAIN_PATTERN.match(domain):
        abort(400, description="geçersiz alan adı")
    return domain


@app.get("/api/v1/sites/<domain>")
def site_info(domain):
    return jsonify(db.get_site_summary(clean_domain(domain)))


@app.post("/api/v1/sites/<domain>/reviews")
def add_review(domain):
    domain = clean_domain(domain)
    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    comment = data.get("comment") or ""

    if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
        abort(400, description="rating 1 ile 5 arasında bir tam sayı olmalı")
    if not isinstance(comment, str):
        abort(400, description="comment metin olmalı")
    comment = comment.strip()
    if len(comment) > 500:
        abort(400, description="yorum en fazla 500 karakter olabilir")

    row = db.insert_review(domain, rating, comment or None)
    return jsonify(serialize(row)), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)