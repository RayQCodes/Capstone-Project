from joblib import load
import numpy as np

_model = None
_columns = None

def load_model(path="model.joblib"):
    global _model, _columns
    obj = load(path)
    _model = obj["model"]
    _columns = obj["features"]
    return _model

def ensure_vector(feat: dict):
    vec = [feat.get(c, 0.0) for c in _columns]
    return np.array([vec], dtype=float)

def is_ready() -> bool:
    return _model is not None
