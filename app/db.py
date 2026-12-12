import os
from sqlalchemy import create_engine, text
DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://guvenlink:guvenlink123@localhost:5432/guvenlink"
)
engine = create_engine(DB_URL, pool_pre_ping=True)

PREDICTION_COLUMNS = ("id, url, predicted_label, probability, source, feedback, feedback_at, "
                      "domain, lookalike_of, created_at")


def ping():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1;"))


def insert_prediction(url, run_id, label, probability, domain, lookalike_of):
    with engine.begin() as conn:
        return conn.execute(text(f"""
            INSERT INTO predictions (url, model_run_id, predicted_label, probability,
                                     source, domain, lookalike_of)
            VALUES (:url, :run_id, :label, :probability, 'live', :domain, :lookalike_of)
            RETURNING {PREDICTION_COLUMNS};
        """), {"url": url, "run_id": run_id, "label": label, "probability": probability,
               "domain": domain, "lookalike_of": lookalike_of}).mappings().one()


def list_predictions(limit, source=None):
    query = f"SELECT {PREDICTION_COLUMNS} FROM predictions"
    params = {"limit": limit}
    if source:
        query += " WHERE source = :source"
        params["source"] = source
    query += " ORDER BY id DESC LIMIT :limit;"
    with engine.connect() as conn:
        return conn.execute(text(query), params).mappings().all()


def set_feedback(prediction_id, feedback):
    with engine.begin() as conn:
        return conn.execute(text(f"""
            UPDATE predictions
            SET feedback = :feedback, feedback_at = NOW()
            WHERE id = :id
            RETURNING {PREDICTION_COLUMNS};
        """), {"id": prediction_id, "feedback": feedback}).mappings().first()


def get_prediction(prediction_id):
    with engine.connect() as conn:
        return conn.execute(text(f"""
            SELECT {PREDICTION_COLUMNS} FROM predictions WHERE id = :id;
        """), {"id": prediction_id}).mappings().first()



def list_model_runs():
    with engine.connect() as conn:
        return conn.execute(text("""
            SELECT id, model_name, accuracy, precision_score, recall_score, f1_score,
                   train_size, test_size, fetch_seconds, train_seconds,
                   is_active, trained_at
            FROM model_runs
            ORDER BY f1_score DESC;
        """)).mappings().all()


def get_stats(run_id):
    with engine.connect() as conn:
        totals = conn.execute(text("""
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE predicted_label = 'phishing') AS phishing,
                   COUNT(*) FILTER (WHERE predicted_label = 'legitimate') AS legitimate,
                   COUNT(*) FILTER (WHERE feedback = 'correct') AS correct,
                   COUNT(*) FILTER (WHERE feedback = 'incorrect') AS incorrect
            FROM predictions
            WHERE source = 'live';
        """)).mappings().one()

        daily = conn.execute(text("""
            SELECT DATE(created_at) AS day,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE predicted_label = 'phishing') AS phishing
            FROM predictions
            WHERE source = 'live' AND created_at >= NOW() - INTERVAL '7 days'
            GROUP BY day
            ORDER BY day;
        """)).mappings().all()

        test_accuracy = conn.execute(text("""
            SELECT AVG((p.predicted_label = u.status)::int)
            FROM predictions p
            JOIN urls u ON u.id = p.url_id
            WHERE p.source = 'test' AND p.model_run_id = :run_id;
        """), {"run_id": run_id}).scalar()

    total = totals["total"]
    rated = totals["correct"] + totals["incorrect"]
    return {
        "live_total": total,
        "live_phishing": totals["phishing"],
        "live_legitimate": totals["legitimate"],
        "phishing_ratio": round(totals["phishing"] / total, 4) if total else 0,
        "feedback_correct": totals["correct"],
        "feedback_incorrect": totals["incorrect"],
        "feedback_accuracy": round(totals["correct"] / rated, 4) if rated else None,
        "test_accuracy": round(float(test_accuracy), 4) if test_accuracy is not None else None,
        "last_7_days": [
            {"day": r["day"].isoformat(), "total": r["total"], "phishing": r["phishing"]}
            for r in daily
        ],

    }


def find_popular_domain(candidates):
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT domain, rank FROM popular_domains
            WHERE domain = ANY(:candidates)
            ORDER BY rank
            LIMIT 1;
        """), {"candidates": candidates}).mappings().first()
    return dict(row) if row else None


def find_brand(words):
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT domain, rank FROM popular_domains
            WHERE name = ANY(:words)
            ORDER BY rank
            LIMIT 1;
        """), {"words": words}).mappings().first()
    return dict(row) if row else None


def find_similar_domain(name, limit):
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT domain, rank, similarity(name, :name) AS score
            FROM popular_domains
            WHERE name % :name
              AND length(name) >= 4
              AND similarity(name, :name) >= :limit
            ORDER BY score DESC, rank
            LIMIT 1;
        """), {"name": name, "limit": limit}).mappings().first()
    if row is None:
        return None
    return {"domain": row["domain"], "rank": row["rank"], "score": round(float(row["score"]), 2)}


def get_site_summary(domain):
    with engine.connect() as conn:
        history = conn.execute(text("""
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE predicted_label = 'phishing') AS phishing
            FROM predictions
            WHERE source = 'live' AND domain = :domain;
        """), {"domain": domain}).mappings().one()

        rating = conn.execute(text("""
            SELECT COUNT(*) AS count, AVG(rating) AS average
            FROM reviews
            WHERE domain = :domain;
        """), {"domain": domain}).mappings().one()

        reviews = conn.execute(text("""
            SELECT id, rating, comment, created_at
            FROM reviews
            WHERE domain = :domain
            ORDER BY created_at DESC
            LIMIT 10;
        """), {"domain": domain}).mappings().all()

    average = round(float(rating["average"]), 1) if rating["average"] is not None else None
    return {
        "domain": domain,
        "history": {"total": history["total"], "phishing": history["phishing"]},
        "rating": {"count": rating["count"], "average": average},
        "reviews": [
            {"id": r["id"], "rating": r["rating"], "comment": r["comment"],
             "created_at": r["created_at"].isoformat()}
            for r in reviews
        ],
    }


def insert_review(domain, rating, comment):
    with engine.begin() as conn:
        return conn.execute(text("""
            INSERT INTO reviews (domain, rating, comment)
            VALUES (:domain, :rating, :comment)
            RETURNING id, domain, rating, comment, created_at;
        """), {"domain": domain, "rating": rating, "comment": comment}).mappings().one()
