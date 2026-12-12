import os
import time
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://guvenlink:guvenlink123@localhost:5432/guvenlink"
)
CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "dataset_phishing.csv"

COLUMNS = [
    "url",
    "length_url", "length_hostname", "ip",
    "nb_dots", "nb_hyphens", "nb_at", "nb_qm", "nb_and", "nb_eq",
    "nb_underscore", "nb_slash", "nb_www",
    "ratio_digits_url", "ratio_digits_host",
    "prefix_suffix", "shortening_service", "phish_hints", "suspecious_tld",
    "status",
]


def main():
    engine = create_engine(DB_URL)

    with engine.connect() as conn:
        existing = conn.execute(text("SELECT COUNT(*) FROM urls")).scalar()

    if existing:
        print(f"urls tablosunda zaten {existing} kayıt var, yükleme atlandı.")
        return

    start = time.time()
    df = pd.read_csv(CSV_PATH, usecols=COLUMNS)[COLUMNS]
    df.to_sql("urls", engine, if_exists="append", index=False,
              method="multi", chunksize=1000)
    print(f"{len(df)} kayıt urls tablosuna yüklendi ({time.time() - start:.2f} sn).")

if __name__ == "__main__":
    main()