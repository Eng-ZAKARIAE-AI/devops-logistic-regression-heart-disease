import pytest


@pytest.fixture
def client():
    from api.server import app

    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def sample_patient():
    return {
        "age": 55,
        "sex": 1,
        "cp": 1,
        "trestbps": 130,
        "chol": 205,
        "fbs": 1,
        "restecg": 0,
        "thalach": 140,
        "exang": 1,
        "oldpeak": 2.3,
        "slope": 1,
        "ca": 2,
        "thal": 3,
    }

