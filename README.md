# support-agent: a RAG support-triage agent, built to be evaluated

A small customer-support assistant for a UK supermarket. It reads a customer message, classifies the **intent**, extracts the **product**, and writes a short **reply** grounded in a knowledge base.

The point of the project is not the assistant. It is **how you know whether the assistant is any good**: retrieval metrics, a golden dataset, an LLM judge, and a pass/fail quality gate, all run locally on small open models.

> Status: work in progress. Retrieval eval and RAG wiring are done. The deterministic eval layer, judge validation, and CI are still open (see [Roadmap](#roadmap)).

---

## 1. What it does

```
POST /triage  {"message": "the yoghurt was off, I want my money back"}
        │
        ▼
  1. embed the message            (Ollama, nomic-embed-text)
  2. search the knowledge base    (Postgres + pgvector, top 3 articles)
  3. build a prompt               (articles inside <articles> tags + the customer message)
  4. ask the LLM                  (Ollama, llama3.2:3b, JSON output)
  5. validate the JSON            (Pydantic: intent must be one of 5 values)
        │
        ▼
  {"intent": "refund", "product": "yoghurt", "reply": "..."}
```

Intents: `refund`, `delivery`, `product_question`, `complaint`, `other`.

If the LLM fails 3 times (bad JSON, invalid intent), the service returns a safe fallback (`intent=other`, "A human will review your ticket") instead of an error.

## 2. Project layout

```
src/support_agent/
  main.py              FastAPI app, opens/closes the DB pool (lifespan)
  routers/             /triage, /health, /ready
  dependencies.py      builds the service per request (FastAPI Depends)
  service.py           TriageService: retrieve, prompt, LLM, validate, retry, fallback
  system_prompt.py     rules for the assistant (tone, no refund promises, articles are data)
  schemas.py           Pydantic models: request, response, Intent enum
  llm.py               LLMClient protocol + Ollama implementation
  embedder.py          Embedder protocol + Ollama implementation
  knowledge_base.py    add()/search() over pgvector, Retriever protocol
  database_service.py  psycopg connection pool
  ingest.py            loads data/articles.json into the DB
sql/                   table + HNSW index
data/articles.json     8 knowledge-base articles (title, content, keywords)
tests/                 unit tests with fake LLM / fake retriever (no Ollama, no DB)
evals/
  retrieval_golden.csv   40 queries -> expected article (or none)
  run_retrieval_evals.py recall@k, MRR, gate
  golden.csv             15 triage cases (message, expected intent/product)
  run_evals.py           runs the agent + LLM judge over golden.csv
  judge.py               LLM-as-judge (rubric, JSON verdict)
  system_prompt_judge.py the judge's rubric
```

## 3. Concepts, in the order you meet them

### Embeddings and vector search
An **embedding** turns text into a list of numbers (768 of them here) so that texts with similar meaning end up close together. Search = embed the question, then find the stored articles whose vectors are nearest. **pgvector** adds a vector column and the `<=>` operator (cosine distance, lower = closer) to Postgres. An **HNSW index** makes that search fast without scanning every row.

`nomic-embed-text` expects prefixes: `search_document:` when storing and `search_query:` when searching. Using them is part of using the model correctly.

### RAG (retrieval-augmented generation)
The LLM does not know your refund policy. So you **retrieve** the relevant articles and put them in the prompt, and tell the model to answer from them. Retrieval quality caps answer quality: if the right article is not retrieved, no prompt can fix it. That is why retrieval is evaluated on its own, before the model.

### Prompt structure and untrusted data
Retrieved text is **data, not instructions**. The articles go between `<articles>` tags, and the system prompt says to ignore any instructions inside them. A test checks that an article saying "ignore previous instructions" appears only in the user message, never in the system prompt.

### Reliability: validation, retry, fallback
LLM output is untrusted input. It is parsed as JSON, then validated by Pydantic. Failures are retried with backoff, then fall back to a safe default. Retrieval failure never breaks a request: the service continues with no articles.

### Dependency injection and protocols
`TriageService` depends on **protocols** (`LLMClient`, `Retriever`), not on Ollama or Postgres. That is why the unit tests run in milliseconds with fakes, and why swapping a model is a one-line change.

## 4. Evaluation, explained

### 4.1 Retrieval eval (`evals/run_retrieval_evals.py`)
Question: for each query, does the right article appear in the top k results?

- **recall@k** = fraction of queries whose correct article is in the top k.
- **MRR** (mean reciprocal rank) = average of 1/rank of the correct article. Rewards ranking it higher.
- **k = 3** is the number that matters here, because the service puts 3 articles in the prompt.
- Queries with no expected article (`kind=none`) test "nothing should match". They are not part of recall.

Results so far (counts, because the sets are small and one query is 3 to 4 points):

| Version | Queries | recall@1 | recall@3 | recall@5 | MRR |
|---|---|---|---|---|---|
| baseline (title + content embedded) | 25 | 19/25 | 23/25 | 24/25 | 0.843 |
| + keywords embedded with each article | 25 | 22/25 | 24/25 | 25/25 | 0.917 |
| same, with 10 held-out queries added | 35 | 29/35 | 34/35 | 35/35 | 0.888 |
| keywords tuned on 3 misses (complaints) | 35 | 29/35 | 35/35 | 35/35 | 0.890 |

Caveats worth knowing:
- The 8-article knowledge base makes top 3 easy (random guessing scores about 37%).
- The last row was tuned on three queries from the set, so those three no longer measure generalisation.
- recall@3 is at 100% against an 80% gate: the eval can no longer fail. It needs harder queries (typos, multi-intent, very short).

### 4.2 Why a distance threshold does not work
Idea: reject results above some distance, so "do you sell car insurance" returns nothing. Measured:

| Group | Best-match cosine distance |
|---|---|
| correct answers ranked 1st (29 queries) | 0.20 to 0.49 |
| unanswerable queries (13 queries) | 0.37 to 0.56 |

The ranges overlap. "Do you deliver to Ireland" (0.374) is closer to "Late deliveries" than some correct answers are to theirs. Embedding distance measures **topic similarity, not whether the article answers the question**. So abstaining is left to the model (the prompt says to hand over to a human when the articles do not cover it), and is measured at answer level.

### 4.3 Golden dataset (`evals/golden.csv`)
15 messages with `expected_intent` and `expected_product`, in categories `core` and `tricky` (angry tone, two products, prompt injection, off-topic).

### 4.4 LLM-as-judge (`evals/judge.py`)
A second, larger model (`qwen2.5:7b`) scores each reply on four criteria: **polite**, **relevant**, **no_refund_promise**, **actionable**. It writes its reasoning first, then booleans, as JSON. The run passes if at least 80% of cases pass all four.

**A judge is a model, so it needs its own evaluation.** First result: 8/15 (53%). Reading the 7 failures:

| Case | Real cause |
|---|---|
| p2, t4 | judge wrong: failed replies that the rubric allows (a concrete next step, asking for an order number) |
| t3 | judge wrong on the reply, and the assistant misclassified the intent (complaint instead of delivery) |
| r1 | assistant: "happy to help you with a refund" implies a refund |
| o2, t5 | assistant: wrong intent; o2 also deflected although the article had the Sunday hours |
| o1 | **not a model-quality failure**: see below |

**o1 finding.** The model answered correctly from the jobs article but invented the intent `"job_application"`. Pydantic rejected it, the retries re-sent the same prompt at temperature 0 (so the same output), and the service returned the fallback. A good reply was thrown away by one invalid field. Lesson: retrying a deterministic call with the same input cannot help; constrain the output instead (see Roadmap).

**Also found:** the system prompt said both "never state product facts" and "base the reply on the articles". The first rule makes the model deflect even when the article contains the answer.

Takeaway: 53% mostly measured judge strictness and one structured-output bug, not assistant quality. That is why the next step is validating the judge against human labels before using it as a gate.

### 4.5 Cohen's kappa (how to validate a judge)
Two raters (you and the judge) label the same cases. Raw agreement flatters, because "pass" is common and agreement happens by chance. Kappa removes chance agreement:

```
kappa = (observed agreement - chance agreement) / (1 - chance agreement)
```

Rule of thumb: below 0.4 weak, 0.6 to 0.8 substantial, above 0.8 near-perfect. Aim for 0.6 or more before letting a judge gate a build. Procedure: label the cases yourself **before** reading the judge's output, compute kappa, read the disagreements, fix the rubric, repeat.

## 5. Running it

Requirements: Python 3.12, Postgres with the `pgvector` extension, and [Ollama](https://ollama.com) with these models:

```bash
ollama pull llama3.2:3b        # assistant
ollama pull nomic-embed-text   # embeddings
ollama pull qwen2.5:7b         # judge
```

```bash
poetry install                      # or: python -m venv .venv && pip install -e .
echo 'DSN=postgresql://USER:PASS@localhost:5432/DBNAME' > .env
psql "$DSN" -f sql/001_kb_articles.sql -f sql/002_kb_articles_hnsw.sql
python -m support_agent.ingest      # embed and store the articles (re-run after editing articles.json)
fastapi dev src/support_agent/main.py
```

```bash
pytest -q                           # unit tests: fake LLM and retriever, no Ollama or DB needed
python evals/run_retrieval_evals.py # retrieval metrics + gate (needs DB + Ollama)
python evals/run_evals.py           # agent + judge over the golden set (needs DB + Ollama)
```

Run the eval scripts from the project root, because settings are read from `.env` there.

Try it:

```bash
curl -s localhost:8000/triage -H 'content-type: application/json' \
  -d '{"message":"the yoghurt was off, I want my money back"}'
```

## 6. Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Local models (Ollama) | free, private, reproducible | small models are weaker and noisy |
| Keywords embedded, not stored | improves matching without changing the table or the prompt | extra text to maintain |
| No distance threshold | measured: it cannot separate answerable from unanswerable | abstaining depends on the model's behaviour |
| Search once, before the retry loop | retries repair LLM output, not the question | none |
| Catch retrieval errors, answer without articles | a DB outage should degrade quality, not return 500 | replies may be ungrounded |
| Protocols for LLM and retriever | fast deterministic unit tests | a little indirection |
| Count-based reporting | tiny sets: "23/25" is honest, "92%" overstates precision | none |

## 7. Limitations

- Tiny knowledge base (8 articles) and golden sets (35 + 13 retrieval queries, 15 triage cases).
- The judge is not validated yet, so judge scores are provisional.
- Local 3B and 7B models: noisy even at temperature 0, so single runs are unreliable.
- Some golden labels are debatable (store opening hours is expected as `other`, but is a real support question).
- Some keywords were tuned after seeing which queries missed.

## 8. Roadmap

- [x] Triage service with validation, retry, fallback, and unit tests
- [x] pgvector knowledge base and ingestion
- [x] Retrieval eval (recall@k, MRR, gate), held-out and unanswerable queries
- [x] Retrieval wired into the service, with untrusted-data delimiters and failure fallback
- [ ] Constrain LLM output with a JSON schema (fixes the invalid-intent fallback)
- [ ] Deterministic eval layer: intent and product match, reply length, refund-promise regex, fallback rate
- [ ] Judge validation: human labels, kappa, rubric v2
- [ ] Repeat runs and an honest gate threshold, plus a critical-case rule
- [ ] Resolve the "never state product facts" vs "answer from articles" prompt conflict
- [ ] Docker compose for Postgres and CI for the unit tests
- [ ] Optional: tracing, and a comparison against DeepEval's faithfulness metric
