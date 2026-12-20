from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.train import load_data, prepare


def test_fixed_holdout():
    frame, _, _ = load_data(Path("data/heart.data"))
    old = prepare(frame.iloc[:303])
    new = prepare(frame)
    assert len(new[3]) == 61 and len(new[2]) == len(frame) - 61
    assert np.array_equal(old[3], new[3])


def test_invalid_data():
    df = pd.read_csv("data/heart.data", header=None, na_values="?")
    with pytest.raises(ValueError):
        prepare(df.iloc[:300])
    with pytest.raises(ValueError):
        prepare(pd.concat([df, df.iloc[:1]]))
    with pytest.raises(ValueError):
        prepare(df.assign(empty=0))
    with pytest.raises(ValueError):
        prepare(df.replace({13: {0: 9}}))
    df.iloc[0, :4] = np.nan
    with pytest.raises(ValueError):
        prepare(df)


def test_hash_mismatch(tmp_path):
    path = tmp_path / "heart.data"
    path.write_bytes(b"invalid")
    (tmp_path / "heart.data.dvc").write_bytes(Path("data/heart.data.dvc").read_bytes())
    with pytest.raises(ValueError, match="DVC"):
        load_data(path)
