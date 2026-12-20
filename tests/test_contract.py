import pandas as pd
import numpy as np
from src.train import prepare


def test_training_only():
    frame = pd.read_csv("data/heart.data", header=None, na_values="?")
    train, test, _, _, scaler = prepare(frame)
    assert scaler.n_samples_seen_ == len(train) < len(frame)
    assert np.isfinite(test).all()
    assert np.allclose(train.mean(axis=0), 0, atol=1e-10)


def test_recovery(client, sample_patient):
    for body in [None, [], dict(sample_patient, age="abcd"), dict(sample_patient, sex=7),
                 dict(sample_patient, chol=-1)]:
        response = client.post("/predict", json=body)
        assert response.status_code == 400 and response.json["error"]
    card = client.get("/model-card").json
    result = client.post("/predict", json=sample_patient).json
    assert result["model_version"] == card["model_version"]
    assert result["probability"] != .5
    assert b"heart_requests_total" in client.get("/metrics").data


def test_model_score_changes_with_input(client, sample_patient):
    first = client.post("/predict", json=sample_patient).get_json()
    other = client.post("/predict", json=dict(sample_patient, ca=0, thal=7)).get_json()
    assert first["model_version"] == other["model_version"]
    assert first["probability"] != other["probability"]


def test_browser_request_policy(client, sample_patient):
    def predict_from(site):
        return client.post("/predict", json=sample_patient, headers={"Sec-Fetch-Site": site})

    assert predict_from("cross-site").status_code == 403
    assert client.post("/predict", data=sample_patient).status_code == 400
    assert predict_from("same-origin").status_code == 200
    assert client.post("/predict", json=sample_patient).status_code == 200
