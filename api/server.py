import json
import time
from pathlib import Path

import joblib
import numpy as np
from flask import Flask, g, jsonify, render_template, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from src.train import sigmoid

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
w = joblib.load("artifacts/model_weights.pkl")
b = joblib.load("artifacts/model_bias.pkl")
scaler = joblib.load("artifacts/scaler.pkl")
card = json.loads(Path("artifacts/card.json").read_text())
sample = json.loads(Path("example.json").read_text())
FEATURE_NAMES = "age sex cp trestbps chol fbs restecg thalach exang oldpeak slope ca thal".split()
choices = dict(sex=[0,1], cp=[1,2,3,4], fbs=[0,1], restecg=[0,1,2], exang=[0,1],
               slope=[1,2,3], ca=[0,1,2,3], thal=[3,6,7])
requests_total = Counter("heart_requests", "Predictions", ["status"])
duration = Histogram("heart_seconds", "Prediction duration")
requests_total.labels("400")


@app.before_request
def start():
    g.start = time.perf_counter()


@app.after_request
def record(response):
    if request.endpoint == "predict":
        requests_total.labels(str(response.status_code)).inc()
        duration.observe(time.perf_counter() - g.start)
    return response


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/")
def index():
    return render_template("index.html", sample=sample, choices=choices)


@app.get("/health")
def health():
    return jsonify(status="ok", model_loaded=True)


@app.get("/model-card")
def model_card():
    return jsonify(card)


@app.post("/predict")
def predict():
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        return jsonify(error="Utilisez la page de prédiction du même site."), 403
    if not request.is_json:
        return jsonify(error="Envoyez les données au format application/json."), 400
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != set(FEATURE_NAMES):
        return jsonify(error="Envoyez un objet JSON avec ces champs uniquement : " +
                       ", ".join(FEATURE_NAMES)), 400
    for key in FEATURE_NAMES:
        value = data[key]
        if type(value) not in (int, float) or not -10000 < value < 10000:
            return jsonify(error=f"{key} : saisissez un nombre fini entre -10000 et 10000 (exclus)."), 400
        if key in choices and value not in choices[key]:
            return jsonify(error=f"{key} : valeurs autorisées {choices[key]}"), 400
        if key in ("age", "chol", "trestbps", "thalach") and value <= 0:
            return jsonify(error=f"{key} : saisissez un nombre positif."), 400
    x = scaler.transform(np.array([[data[f] for f in FEATURE_NAMES]]))
    z = float((x @ w + b)[0])
    p = float(sigmoid(z))
    pred = int(p >= .5)
    return jsonify(logit=round(z, 4), probability=p, prediction=pred,
                   label="Maladie cardiaque" if pred else "Pas de maladie",
                   model_version=card["model_version"])


if __name__ == "__main__":
    app.run()
