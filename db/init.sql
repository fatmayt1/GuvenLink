CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE urls (
    id                  SERIAL PRIMARY KEY,
    url                 TEXT NOT NULL,
    length_url          INT NOT NULL,
    length_hostname     INT NOT NULL,
    ip                  SMALLINT NOT NULL,
    nb_dots             INT NOT NULL,
    nb_hyphens          INT NOT NULL,
    nb_at               INT NOT NULL,
    nb_qm               INT NOT NULL,
    nb_and              INT NOT NULL,
    nb_eq               INT NOT NULL,
    nb_underscore       INT NOT NULL,
    nb_slash            INT NOT NULL,
    nb_www              INT NOT NULL,
    ratio_digits_url    REAL NOT NULL,
    ratio_digits_host   REAL NOT NULL,
    prefix_suffix       SMALLINT NOT NULL,
    shortening_service  SMALLINT NOT NULL,
    phish_hints         INT NOT NULL,
    suspecious_tld      SMALLINT NOT NULL,
    status              VARCHAR(10) NOT NULL CHECK (status IN ('legitimate', 'phishing')),
    created_at          TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE model_runs (
    id               SERIAL PRIMARY KEY,
    model_name       VARCHAR(50) NOT NULL,
    accuracy         REAL NOT NULL,
    precision_score  REAL NOT NULL,
    recall_score     REAL NOT NULL,
    f1_score         REAL NOT NULL,
    train_size       INT NOT NULL,
    test_size        INT NOT NULL,
    fetch_seconds    REAL,
    train_seconds    REAL,
    is_active        BOOLEAN NOT NULL DEFAULT FALSE,
    trained_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE predictions (
    id               SERIAL PRIMARY KEY,
    url              TEXT NOT NULL,
    url_id           INT REFERENCES urls(id) ON DELETE SET NULL,
    model_run_id     INT NOT NULL REFERENCES model_runs(id) ON DELETE CASCADE,
    predicted_label  VARCHAR(10) NOT NULL CHECK (predicted_label IN ('legitimate', 'phishing')),
    probability      REAL NOT NULL CHECK (probability BETWEEN 0 AND 1),
    source           VARCHAR(10) NOT NULL CHECK (source IN ('test', 'live')),
    feedback         VARCHAR(10) CHECK (feedback IN ('correct', 'incorrect')),
    feedback_at      TIMESTAMP,
    domain           TEXT,
    lookalike_of     TEXT,
    created_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE popular_domains (
    rank    INT PRIMARY KEY,
    domain  TEXT NOT NULL UNIQUE,
    name    TEXT NOT NULL
);

CREATE TABLE reviews (
    id          SERIAL PRIMARY KEY,
    domain      TEXT NOT NULL,
    rating      SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT CHECK (char_length(comment) <= 500),
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_urls_status ON urls(status);
CREATE INDEX idx_predictions_created ON predictions(created_at DESC);
CREATE INDEX idx_predictions_run ON predictions(model_run_id);
CREATE INDEX idx_predictions_domain ON predictions(domain);
CREATE INDEX idx_popular_name ON popular_domains(name);
CREATE INDEX idx_popular_name_trgm ON popular_domains USING GIN (name gin_trgm_ops);
CREATE INDEX idx_reviews_domain ON reviews(domain, created_at DESC);
