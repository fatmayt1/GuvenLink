import os
import time
from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy import create_engine, text
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (accuracy_score, precision_score,
                             recall_score, f1_score, confusion_matrix)

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://guvenlink:guvenlink123@localhost:5432/guvenlink"
)
MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).resolve().parent / "model.pkl"))

FEATURES = [
    "length_url", "length_hostname", "ip",
    "nb_dots", "nb_hyphens", "nb_at", "nb_qm", "nb_and", "nb_eq",
    "nb_underscore", "nb_slash", "nb_www",
    "ratio_digits_url", "ratio_digits_host",
    "prefix_suffix", "shortening_service", "phish_hints", "suspecious_tld",
]


def load_data(engine):
    query = text(f"SELECT id, url, {', '.join(FEATURES)}, status FROM urls;")
    start = time.time()
    df = pd.read_sql(query, engine)
    seconds = time.time() - start
    print(f"[1] Veritabanından {len(df)} satır çekildi ({seconds:.2f} sn)")
    return df, seconds


def preprocess(df):
    missing = int(df[FEATURES].isna().sum().sum())
    df = df.dropna(subset=FEATURES)
    before = len(df)
    df = df.drop_duplicates(subset="url").copy()
    df["label"] = (df["status"] == "phishing").astype(int)
    print(f"[2] Eksik değer: {missing} | Tekrar eden URL: {before - len(df)} "
          f"| Kalan satır: {len(df)}")
    return df


def get_models():
    return {
        "LogisticRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(max_iter=1000)),
        ]),
        "KNN": Pipeline([
            ("scaler", StandardScaler()),
            ("model", KNeighborsClassifier(n_neighbors=5)),
        ]),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, random_state=42, n_jobs=-1
        ),
        "GradientBoosting": GradientBoostingClassifier(random_state=42),
    }


def evaluate(y_true, y_pred):
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred),
        "recall": recall_score(y_true, y_pred),
        "f1": f1_score(y_true, y_pred),
    }


def save_run(engine, name, m, train_size, test_size, fetch_seconds, train_seconds):
    with engine.begin() as conn:
        return conn.execute(text("""
            INSERT INTO model_runs (model_name, accuracy, precision_score,
                                    recall_score, f1_score, train_size, test_size,
                                    fetch_seconds, train_seconds)
            VALUES (:name, :acc, :prec, :rec, :f1, :tr, :te, :fs, :ts)
            RETURNING id;
        """), {"name": name, "acc": m["accuracy"], "prec": m["precision"],
               "rec": m["recall"], "f1": m["f1"], "tr": train_size,
               "te": test_size, "fs": fetch_seconds, "ts": train_seconds}).scalar()


def save_predictions(engine, test_df, y_pred, y_proba, run_id):
    out = pd.DataFrame({
        "url": test_df["url"].values,
        "url_id": test_df["id"].values,
        "model_run_id": run_id,
        "predicted_label": ["phishing" if p == 1 else "legitimate" for p in y_pred],
        "probability": y_proba,
        "source": "test",
    })
    out.to_sql("predictions", engine, if_exists="append", index=False,
               method="multi", chunksize=1000)
    print(f"[5] {len(out)} test tahmini predictions tablosuna yazıldı")


def main():
    engine = create_engine(DB_URL)

    df, fetch_seconds = load_data(engine)
    df = preprocess(df)

    train_df, test_df = train_test_split(
        df, test_size=0.2, stratify=df["label"], random_state=42
    )
    X_train, y_train = train_df[FEATURES], train_df["label"]
    X_test, y_test = test_df[FEATURES], test_df["label"]
    print(f"[3] Eğitim: {len(train_df)} | Test: {len(test_df)}")

    results = []
    for name, model in get_models().items():
        start = time.time()
        model.fit(X_train, y_train)
        train_seconds = time.time() - start

        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        m = evaluate(y_test, y_pred)
        run_id = save_run(engine, name, m, len(train_df), len(test_df),
                          fetch_seconds, train_seconds)

        print(f"\n[4] {name} (run_id={run_id}, eğitim {train_seconds:.2f} sn)")
        for k, v in m.items():
            print(f"    {k:<10}: {v:.4f}")
        print(f"    Karışıklık matrisi [[TN, FP], [FN, TP]]: "
              f"{confusion_matrix(y_test, y_pred).tolist()}")

        results.append({"name": name, "model": model, "metrics": m,
                        "run_id": run_id, "y_pred": y_pred, "y_proba": y_proba})

    best = max(results, key=lambda r: r["metrics"]["f1"])
    with engine.begin() as conn:
        conn.execute(text("UPDATE model_runs SET is_active = (id = :id);"),
                     {"id": best["run_id"]})

    print(f"\n[5] En iyi model: {best['name']} (F1 = {best['metrics']['f1']:.4f})")
    save_predictions(engine, test_df, best["y_pred"], best["y_proba"], best["run_id"])

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best["model"], "features": FEATURES,
                 "run_id": best["run_id"], "name": best["name"]}, MODEL_PATH)
    print(f"[5] Model kaydedildi: {MODEL_PATH.name}")


if __name__ == "__main__":
    main()