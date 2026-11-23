"""Parent review page for the child Q&A library: approve, edit or reject answers before the child hears them.

    uv run pet-review            # then open http://127.0.0.1:8732 on the Mac mini

Listens on 127.0.0.1 only, on its own port. The pet's port (8730) is the one Tailscale serves to the iPad, so the child
can never open this page. Changes are written to DATA_DIR/library/qa_status.json (the seed files in the repo are never
changed) and the pet uses them on its next answer, with no restart.

Order: "batch 1" is the first BATCH_SIZE entries in priority order:
  1. entries close to questions the child has actually asked (computed here from the local database; only entry ids
     leave that computation, and nothing is written anywhere)
  2. entries used by the faithfulness evaluation (evals/faithfulness_cases.json), so its "after review" numbers become real
  3. the rest, one per topic in turn, so a small batch covers many topics
"""

import json
import sqlite3
from collections import Counter
from pathlib import Path

from curiosity_pet import config
from curiosity_pet.qa import STATUSES, QAStore

PORT = 8732
BATCH_SIZE = 100
PAGE = Path(__file__).parent / "parent_web" / "review.html"
EVAL_CASES = Path(__file__).parents[2] / "evals" / "faithfulness_cases.json"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


def asked_counts(store: QAStore, db_path: Path) -> Counter:
    """How many of the child's logged questions each entry is close to. Read-only; only ids are returned."""
    if not db_path.exists():
        return Counter()
    try:
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as db:
            rows = db.execute("SELECT question, lang FROM turns UNION ALL SELECT question, lang FROM unanswered").fetchall()
    except sqlite3.Error:
        return Counter()
    saved, store.status = store.status, (lambda _id: "approved")  # compare against every entry, not just approved ones
    try:
        hits = Counter()
        for question, lang in rows:
            close = store.candidates(question, lang if lang in ("zh", "en") else "zh", floor=0.6, k=1)
            if close:
                hits[close[0][1].id] += 1
        return hits
    finally:
        store.status = saved


def eval_ids(path: Path = EVAL_CASES) -> list[str]:
    try:
        return [c["qa"] for c in json.loads(path.read_text(encoding="utf-8"))["cases"] if c.get("qa")]
    except (OSError, ValueError, KeyError):
        return []


def priority(store: QAStore, asked: Counter, evaluated: list[str]) -> list[str]:
    qa = [e for e in store.entries().values() if e.kind == "qa"]
    # Online AI answers she actually got come first: they are real questions, and approving one moves it offline
    order = [e.id for e in qa if e.topic == "online"] + [i for i, _ in asked.most_common()] + evaluated
    by_topic: dict[str, list[str]] = {}
    for e in qa:
        by_topic.setdefault(f"{e.lang}:{e.topic}", []).append(e.id)
    queues = list(by_topic.values())
    while any(queues):
        for q in queues:
            if q:
                order.append(q.pop(0))
    known = {e.id for e in qa}
    return [i for i in dict.fromkeys(order) if i in known]


def create_app(store: QAStore | None = None, db_path: Path | None = None, evaluated: list[str] | None = None):
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.middleware.trustedhost import TrustedHostMiddleware
    from fastapi.responses import HTMLResponse

    store = store or QAStore()
    db_path = db_path or config.DATA_DIR / "pet.db"
    asked_n = asked_counts(store, db_path)
    order = priority(store, asked_n, eval_ids() if evaluated is None else evaluated)
    asked = set(asked_n)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

    def row(qa_id: str, rank: int) -> dict:
        seed, now = store.entries()[qa_id], store.effective(qa_id)
        return {"id": qa_id, "rank": rank, "batch": 1 if rank <= BATCH_SIZE else 2, "lang": seed.lang, "topic": seed.topic,
                "q": seed.q, "alt": seed.alt, "extra_alt": now.alt[len(seed.alt):], "a": now.a, "seed_a": seed.a,
                "edited": now.a != seed.a, "check": seed.check, "status": store.status(qa_id), "asked": qa_id in asked}

    @app.get("/", response_class=HTMLResponse)
    def page():
        return PAGE.read_text(encoding="utf-8")

    @app.get("/api/entries")
    def entries():
        rows = [row(i, n) for n, i in enumerate(order, 1)]
        batch = [r for r in rows if r["batch"] == 1]
        return {"entries": rows, "batch_size": BATCH_SIZE,
                "counts": {s: sum(r["status"] == s for r in batch) for s in STATUSES},
                "total": {s: sum(r["status"] == s for r in rows) for s in STATUSES}}

    @app.post("/api/entries/{qa_id}")
    async def update(qa_id: str, request: Request):
        # Only this page may change answers: a page on another site sends its own Origin
        origin = request.headers.get("origin", "")
        if origin and origin.split("//")[-1].split(":")[0] not in ALLOWED_HOSTS:
            raise HTTPException(403)
        if qa_id not in store.entries():
            raise HTTPException(404)
        body = await request.json()
        if "a" in body or "alt" in body:
            store.edit(qa_id, a=body.get("a"), alt=body.get("alt"))
        if body.get("status") in STATUSES:
            store.set_status([qa_id], body["status"])
        return row(qa_id, order.index(qa_id) + 1 if qa_id in order else 0)

    return app


def main(argv=None):
    import argparse

    import uvicorn

    ap = argparse.ArgumentParser(description="Parent review page for the child Q&A library (this Mac only)")
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args(argv)
    print(f"Parent review page: http://127.0.0.1:{args.port}  (this Mac only; answers saved to {QAStore().status_path})")
    uvicorn.run(create_app(), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
