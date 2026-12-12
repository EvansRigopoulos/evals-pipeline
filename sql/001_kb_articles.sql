CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS kb_articles (
    id        SERIAL PRIMARY KEY,
    title     TEXT NOT NULL UNIQUE,
    content   TEXT NOT NULL,
    embedding VECTOR(768) NOT NULL
);
