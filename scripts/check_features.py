import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy import create_engine

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from features import extract_features

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://guvenlink:guvenlink123@localhost:5432/guvenlink"
)
def main():
    engine = create_engine(DB_URL)
    df = pd.read_sql("SELECT * FROM urls;", engine)
    ours = pd.DataFrame([extract_features(u) for u in df["url"]])

    print(f"{'Özellik':<20} Eşleşme oranı")
    print("-" * 34)
    rates = []
    for col in ours.columns:
        rate = np.isclose(ours[col], df[col], atol=1e-3).mean() * 100
        rates.append(rate)
        print(f"{col:<20} %{rate:5.1f}")
    print("-" * 34)
    print(f"{'Ortalama':<20} %{np.mean(rates):5.1f}")

if __name__ == "__main__":
    main()