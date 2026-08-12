# K12 Math Content Matcher & QA Scorer

A small, real, working prototype exploring two problems from Darsel's stack:
**automated content matching** (routing a student's error to the right
remediation content) and **automated QA/content scoring** (flagging
low-confidence matches for a human to check instead of silently serving
them).

This is a scoped prototype, not a production system. It was built to
demonstrate an approach and a working pipeline — Python + MySQL + a content-
matching algorithm with a QA layer — not to claim production-grade accuracy
on a 32-item content bank.

## What it does

1. Loads a small K12 math content bank (`data/content_bank.json` — 32 items
   across fractions, algebra, geometry, percentages, decimals, and more)
   and a set of student error descriptions (`data/student_responses.json`)
   into a relational database.
2. For each student response, matches it against the content bank using
   TF-IDF + cosine similarity (`matcher.py`).
3. Attaches a confidence score to every match. Matches below a tuned
   threshold are flagged for human review instead of being trusted
   automatically — this is the QA-automation piece.
4. Writes results to a `content_matches` table and prints a QA summary.

## Why TF-IDF and not embeddings

TF-IDF is fast, has no model download, and is easy to reason about and
test in a few hours. A production version could swap in sentence
embeddings (e.g. `sentence-transformers`) without changing anything
downstream of `ContentMatcher.match()` — the interface (response in,
`MatchResult` out) stays the same.

## Setup

```bash
pip install -r requirements.txt
```

By default this runs against local SQLite (`local.db`, zero setup). To
point it at real MySQL:

```bash
mysql -h <host> -u <user> -p <db> < db/schema.sql
DATABASE_URL="mysql+pymysql://user:password@host:port/dbname" python run_pipeline.py
```

Local dev and CI use SQLite for speed; the deployed path is the same code
against MySQL — same models, same queries, different connection string.

## Run it

```bash
python run_pipeline.py
```

Prints every match with its confidence score and a QA summary of what got
flagged.

## Run the tests

```bash
pytest tests/ -v
```

7 tests: correct matches on clear cases, flagging on vague/garbage input,
empty-input handling, batch matching, and a guard against an empty content
bank.

## Known limitations (honestly, not buried)

- **TF-IDF has no semantic understanding.** It matches on shared vocabulary,
  not meaning. One sample case (`S-1048`, an order-of-operations error) gets
  mismatched to a fractions item because the two share more surface tokens
  than the order-of-operations item does. An embeddings-based matcher would
  likely fix this — noted as the first real improvement, not something I
  papered over.
- **The confidence threshold (0.30) is tuned to this specific 32-item
  content bank.** It will need re-tuning as the content bank grows, and a
  real deployment should track false-flag / missed-flag rates over time
  rather than trust a static cutoff indefinitely.
- **The dataset is small and hand-written**, not real student data. It's
  sized to be honestly checkable in a few hours, not to claim
  production-scale accuracy.

## Stack

Python · MySQL (PyMySQL) · SQLAlchemy · scikit-learn (TF-IDF, cosine
similarity) · pytest
