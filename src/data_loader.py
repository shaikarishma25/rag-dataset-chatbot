from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/college_faq.csv"


def load_data(path=DATA):
    return pd.read_csv(path, dtype=str).fillna("")
