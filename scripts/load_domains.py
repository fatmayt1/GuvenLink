import os
import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from site_check import domain_name

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://guvenlink:guvenlink123@localhost:5432/guvenlink"
)
ZIP_PATH = Path(__file__).resolve().parent.parent / "data" / "tranco_top1m.zip"
LIMIT = 100_000


def main():
    engine = create_engine(DB_URL)

    with engine.connect() as conn:
        existing = conn.execute(text("SELECT COUNT(*) FROM popular_domains")).scalar()

    if existing:
        print(f"popular_domains tablosunda zaten {existing} kayıt var, yükleme atlandı.")
        return

    start = time.time()
    df = pd.read_csv(ZIP_PATH, header=None, names=["rank", "domain"], nrows=LIMIT)
    df["name"] = df["domain"].map(domain_name).str.replace("-", "", regex=False)
    df.to_sql("popular_domains", engine, if_exists="append", index=False,
              method="multi", chunksize=5000)
    print(f"{len(df)} popüler alan adı yüklendi ({time.time() - start:.2f} sn).")


if __name__ == "__main__":
    main()
