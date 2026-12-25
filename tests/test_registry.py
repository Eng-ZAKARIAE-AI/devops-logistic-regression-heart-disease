import sys
from unittest.mock import MagicMock

import numpy as np
import pytest
from sklearn.preprocessing import StandardScaler

from src.train import record, sigmoid


@pytest.mark.parametrize("accepted", [False, True])
def test_registry_decision(monkeypatch, accepted):
    tracking = MagicMock()
    monkeypatch.setitem(sys.modules, "mlflow", tracking)
    tracking.start_run.return_value.__enter__.return_value.info.run_id = "run-1"
    tracking.get_artifact_uri.return_value = "runs:/run-1/model"
    client = tracking.MlflowClient.return_value
    client.search_registered_models.return_value = []
    client.create_model_version.return_value.version = "3"
    card = {
        "dataset_version": "D2", "config": "C2", "dvc_hash": "sample",
        "git_commit": "abc", "model_version": "test", "min_f1": 0.8,
        "train_rows": 4, "test_rows": 2, "params": {"lr": 0.1},
        "metrics": {"f1": 0.9 if accepted else 0.6}, "accepted": accepted,
    }
    rows = np.array([[2., 5.], [8., 9.]])
    scaler = StandardScaler().fit(rows)
    weights = np.array([0.5, -0.2])
    validation = scaler.transform(rows)
    record(card, weights, 0.1, scaler, validation)

    assert card["mlflow_run_id"] == "run-1"
    tracking.log_dict.assert_called_once_with(card, "card.json")
    tracking.log_metrics.assert_called_once_with(card["metrics"])
    decision = "accepted" if accepted else "rejected"
    tracking.set_tags.assert_called_once_with({"decision": decision, "model_version": "test"})
    if not accepted:
        tracking.sklearn.save_model.assert_not_called()
        client.create_model_version.assert_not_called()
        assert "registry_version" not in card
        return

    model = tracking.sklearn.save_model.call_args.args[0]
    np.testing.assert_allclose(model.predict_proba(rows)[:, 1], sigmoid(validation @ weights + 0.1))
    client.create_registered_model.assert_called_once_with("HeartLogisticRegression")
    client.create_model_version.assert_called_once_with(
        "HeartLogisticRegression", source="runs:/run-1/model", run_id="run-1",
        tags={"dataset": "D2", "config": "C2", "git_commit": "abc"},
    )
    assert card["registry_version"] == 3
