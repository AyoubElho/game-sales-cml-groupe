"""Load the frozen catalogue and construct release-time features."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data/vgsales.csv"
DIGEST = json.loads(DATA.with_name("dataset.json").read_text())["sha256"]
CATEGORICAL = ["Platform", "Genre", "Publisher"]
FEATURES = [*CATEGORICAL, "Year"]
KEY = ["Name", "Platform", "Year"]
TEST_START = 2012
LAST_YEAR = 2014
VALIDATION_WINDOWS = [(2006, 2007), (2008, 2009), (2010, 2011)]


def load_data(path=DATA, *, expected_hash=DIGEST):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Run 'python -m src.fetch_data' "
            "from the project root before starting the experiment."
        )
    if expected_hash and sha256(path.read_bytes()).hexdigest() != expected_hash:
        raise ValueError("Dataset checksum mismatch")
    frame = pd.read_csv(path)
    required = {"Name", "Global_Sales", *FEATURES}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    sales = pd.to_numeric(frame["Global_Sales"], errors="raise")
    if not np.isfinite(sales).all() or (sales < 0).any():
        raise ValueError("Global_Sales must be finite and nonnegative")
    years = pd.to_numeric(frame["Year"], errors="raise")
    known = years.dropna()
    if not np.isfinite(known).all() or (known % 1 != 0).any():
        raise ValueError("Release years must be integers")
    frame["Year"] = years
    frame["hit"] = (sales >= 1.0).astype(int)
    audit = {"raw_rows": len(frame), "missing_year": int(years.isna().sum()),
             "after_cutoff": int((years > LAST_YEAR).sum()),
             "missing_publisher_raw": int(frame["Publisher"].isna().sum())}
    frame = frame.loc[years <= LAST_YEAR].copy()
    duplicate = frame.duplicated(KEY, keep=False)
    audit["ambiguous_release_rows"] = int(duplicate.sum())
    clean = frame.loc[~duplicate, [*FEATURES, "hit"]].reset_index(drop=True)
    clean["Year"] = clean["Year"].astype(int)
    return clean, audit


def partition(frame, start, end):
    train = frame.loc[frame.Year < start]
    valid = frame.loc[frame.Year.between(start, end)]
    if any(part.hit.nunique() != 2 for part in (train, valid)):
        raise ValueError(f"Both classes required in training and evaluation for {start}–{end}")
    return train, valid
