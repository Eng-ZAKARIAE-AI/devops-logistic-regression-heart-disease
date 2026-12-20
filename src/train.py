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
    # Keep the original Cleveland holdout fixed, even when new rows arrive.
    if df.shape[1] != 14 or len(df) < 303 or not df[13].isin(range(5)).all():
        raise ValueError("Cleveland incomplet ou cible invalide")
    X = df.iloc[:, :13].astype(float)
    y = (df[13] > 0).astype(int).to_numpy()
    if np.isinf(X).any().any() or X.duplicated().any() or X.isna().sum(axis=1).max() > 3:
        raise ValueError("Valeurs infinies, doublons ou lignes trop incomplètes")
    train, test, a, b = train_test_split(
        X.iloc[:303], y[:303], test_size=.2, random_state=42, stratify=y[:303]
    )
    if len(df) > 303:
        train = pd.concat([train, X.iloc[303:]])
        a = np.concatenate([a, y[303:]])
    median = train.median()
    if median.isna().any() or len(np.unique(b)) != 2:
        raise ValueError("Colonne vide ou classe absente")
    scaler = StandardScaler().fit(train.fillna(median).to_numpy())
    return (scaler.transform(train.fillna(median).to_numpy()),
            scaler.transform(test.fillna(median).to_numpy()), a, b, scaler)


def load_data(path):
    import yaml

    ref = yaml.safe_load(Path(str(path) + ".dvc").read_text())
    payload = path.read_bytes()
    checksum = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    if ref["outs"][0]["md5"] != checksum or ref["outs"][0]["size"] != len(payload):
        raise ValueError("Empreinte ou taille DVC invalide")
    base = b"".join(payload.splitlines(keepends=True)[:303])
    if hashlib.md5(base, usedforsecurity=False).hexdigest() != "2d91a8ff69cfd9616aa47b59d6f843db":
        raise ValueError("La cohorte de référence a changé")
    return pd.read_csv(path, header=None, na_values="?"), checksum, ref["meta"]["dataset_version"]


def record(card, weights, bias, scaler, validation):
    import mlflow
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    client = mlflow.MlflowClient()
    mlflow.set_experiment("heart")
    name = "HeartLogisticRegression"
    label = f"{card['dataset_version']}-{card['config']}"
    with mlflow.start_run(run_name=label) as run:
        rid = run.info.run_id
        card["mlflow_run_id"] = rid
        mlflow.log_params({**card["params"], **{k: card[k] for k in (
            "dataset_version", "config", "dvc_hash", "git_commit", "min_f1", "train_rows", "test_rows")}})
        mlflow.log_metrics(card["metrics"])
        mlflow.set_tags({"decision": "accepted" if card["accepted"] else "rejected",
                         "model_version": card["model_version"]})
        mlflow.log_artifact("training.json")
        mlflow.log_artifact("data/heart.data.dvc")
        if card["accepted"]:
            # Package the NumPy coefficients without fitting another model.
            clf = LogisticRegression()
            clf.classes_ = np.array([0, 1])
            clf.coef_ = weights.reshape(1, -1)
            clf.intercept_ = np.array([bias])
            clf.n_features_in_ = weights.size
            np.testing.assert_allclose(clf.predict_proba(validation)[:, 1],
                                       sigmoid(validation @ weights + bias), atol=1e-12)
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:
                location = str(Path(tmp) / "model")
                mlflow.sklearn.save_model(make_pipeline(scaler, clf), location,
                                         pip_requirements=["numpy", "scikit-learn"])
                mlflow.log_artifacts(location, "model")
            if not client.search_registered_models(filter_string=f"name = '{name}'"):
                client.create_registered_model(name)
            version = client.create_model_version(
                name, source=mlflow.get_artifact_uri("model"), run_id=rid,
                tags={"dataset": card["dataset_version"], "config": card["config"],
                      "git_commit": card["git_commit"]})
            card["registry_version"] = int(version.version)
            mlflow.set_tag("registry_version", str(version.version))
        mlflow.log_dict(card, "card.json")


def main():
    start = time.perf_counter()
    config = json.loads(Path("training.json").read_text())
    df, checksum, dataset = load_data(Path("data/heart.data"))
    train, test, y, target, scaler = prepare(df)
    w, b, loss = train_logistic_regression(train, y, **config["params"])
    score = float(f1_score(target, sigmoid(test @ w + b) >= .5, average="macro"))
    threshold = 0.75
    accepted = bool(np.isfinite(loss) and score >= threshold)
    digest = hashlib.sha256(w.tobytes() + np.array(b).tobytes() + scaler.mean_.tobytes()
                            + scaler.scale_.tobytes() + checksum.encode()
                            + json.dumps(config, sort_keys=True).encode()).hexdigest()
    card = dict(config, architecture="LogisticRegressionNumPy", model_version=digest,
                dataset_version=dataset, train_rows=len(train), test_rows=len(test),
                dvc_hash=checksum, git_commit=os.getenv("GITHUB_SHA", "local"),
                metrics={"f1_macro": score, "train_loss": float(loss)}, mlflow_run_id=None,
                accepted=accepted, min_f1=threshold, registry_version=None)
    if os.getenv("MLFLOW_TRACKING_URI"):
        record(card, w, b, scaler, test)
    print(json.dumps(card), "seconds", time.perf_counter() - start)
    Path("candidate.json").write_text(json.dumps(card, indent=2))
    if not accepted:
        raise SystemExit(f"Promotion refusée : F1 macro {score:.6f} < {threshold}")
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    for name, obj in zip(("model_weights", "model_bias", "scaler"), (w, b, scaler)):
        joblib.dump(obj, out / (name + ".pkl"))
    (out / "card.json").write_text(json.dumps(card, indent=2))


if __name__ == "__main__":
    main()
