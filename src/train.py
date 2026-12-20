import hashlib
import json
import os
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -700, 700)))


def train_logistic_regression(X, y, lr=0.1, epochs=2000, verbose=True):
    w, b = np.zeros(X.shape[1]), 0.0
    for epoch in range(epochs):
        error = sigmoid(X @ w + b) - y
        w -= lr * (X.T @ error) / len(y)
        b -= lr * float(error.mean())
    scores = X @ w + b
    loss = np.mean(np.logaddexp(0, scores) - y * scores)
    return w, b, loss


def prepare(df):
    if df.shape[1] != 14 or not df[13].isin(range(5)).all():
        raise ValueError("14 colonnes et cible entière de 0 à 4 requises")
    X = df.iloc[:, :13].astype(float)
    y = (df[13] > 0).astype(int).to_numpy()
    if np.isinf(X).any().any() or len(np.unique(y)) != 2:
        raise ValueError("Données non finies ou classe absente")
    train, test, a, b = train_test_split(X, y, test_size=.2, random_state=42, stratify=y)
    median = train.median()
    if median.isna().any():
        raise ValueError("Colonne vide")
    scaler = StandardScaler().fit(train.fillna(median).to_numpy())
    return (scaler.transform(train.fillna(median).to_numpy()),
            scaler.transform(test.fillna(median).to_numpy()), a, b, scaler)


def main():
    start = time.perf_counter()
    config = json.loads(Path("training.json").read_text())
    path = Path("data/heart.data")
    checksum = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
    if checksum not in Path("data/heart.data.dvc").read_text():
        raise ValueError("Données différentes de la référence DVC")
    train, test, y, target, scaler = prepare(pd.read_csv(path, header=None, na_values="?"))
    w, b, loss = train_logistic_regression(train, y, **config["params"])
    score = float(f1_score(target, sigmoid(test @ w + b) >= .5, average="macro"))
    accepted = bool(np.isfinite(loss) and score >= config["min_f1"])
    version = hashlib.sha256(w.tobytes() + np.array(b).tobytes() + scaler.mean_.tobytes()
                             + scaler.scale_.tobytes() + checksum.encode()
                             + json.dumps(config, sort_keys=True).encode()).hexdigest()
    card = dict(config, architecture="LogisticRegressionNumPy", model_version=version,
                dvc_hash=checksum, git_commit=os.getenv("GITHUB_SHA", "local"),
                metrics={"f1_macro": score}, mlflow_run_id=None)
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    if os.getenv("MLFLOW_TRACKING_URI"):
        import mlflow
        mlflow.set_experiment("heart")
        with mlflow.start_run() as run:
            card["mlflow_run_id"] = run.info.run_id
            mlflow.log_params(config["params"])
            mlflow.log_metric("f1_macro", score)
            mlflow.set_tag("accepted", str(accepted))
            mlflow.log_dict(card, "card.json")
            if accepted:
                mlflow.log_dict(dict(weights=w.tolist(), bias=b, mean=scaler.mean_.tolist(),
                                     scale=scaler.scale_.tolist()), "model.json")
    print(card, "seconds", time.perf_counter() - start)
    if not accepted:
        raise SystemExit("Promotion refusée")
    for name, obj in zip(("model_weights", "model_bias", "scaler"), (w, b, scaler)):
        joblib.dump(obj, out / (name + ".pkl"))
    (out / "card.json").write_text(json.dumps(card))


if __name__ == "__main__":
    main()
