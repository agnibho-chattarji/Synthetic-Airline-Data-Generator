import os, uuid
from datetime import timedelta
import numpy as np
import pandas as pd

def uid() -> str:
    import uuid
    return str(uuid.uuid4())

def rng(seed=None):
    if seed is None:
        return np.random.default_rng()
    return np.random.default_rng(int(seed))

def dt_range(start, end, freq="5min"):
    return pd.date_range(start, end, freq=freq, inclusive="left")

def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)
