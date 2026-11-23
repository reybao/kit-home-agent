"""Answer faithfulness: is the page right, does the page hold the answer, and is what the pet says right?

Each case (evals/faithfulness_cases.json) is scored on three separate layers, so a wrong answer can be traced to the
step that caused it:
  1. page    the material attached is about the topic (a listed library title, or the expected Q&A entry)
  2. holds   the material text the model is given (the first REFERENCE_CHARS) contains every key fact
  3. spoken  what the pet says contains every key fact and none of the known wrong explanations
plus "unsupported credit": the pet says it found the answer ("我在...查到", "I found it") although the material does
not hold it, which is the moon failure from the midpoint demo.

Configurations (same retrieval code as the pet; the library and the local model only, no network):
  current      today's pet: Q&A entries as they are now (all pending, so never used), library page retold by the model
  strict       same material, a stricter retelling prompt (say only what the material says; if it does not answer,
               say so and mark the rest as a guess)
  qa_retold    every Q&A entry treated as approved (simulates the parent review), today's prompt: the model retells
               the approved answer, as today's code would after the review
  qa_verbatim  every Q&A entry treated as approved; an approved answer is spoken word for word, otherwise "strict"
  shipped_pending / shipped_approved  the pet after this evaluation (pass --configs shipped_pending,shipped_approved).
  shipped_real     the pet with the review state actually recorded (parent and delegated reviews).
  Note: "current" and "strict" now run with the first-person fix too, so they no longer reproduce the
  "不像知识提问" rows of the first run.

Scoring is by phrase matching and is a first pass only: the per-answer table is meant to be read, and the summary
says which numbers are automatic. Questions are written by the developer, never the child's own words.

Usage: uv run python evals/faithfulness_eval.py [--configs current,strict] [--only 月亮] [--out evals/results/x]
"""

import argparse
import json
import re
import time
from pathlib import Path

from curiosity_pet import prompts
from curiosity_pet.llm import stream_chat
from curiosity_pet.lookup import Researcher
from curiosity_pet.qa import QAStore
from curiosity_pet.search import LibraryProvider, label as source_label

CASES = Path(__file__).with_name("faithfulness_cases.json")
CONFIGS = ("current", "strict", "qa_retold", "qa_verbatim")
# The pet as shipped after this evaluation (strict prompt, approved answers word for word, first-person questions may
# use the library): before and after the parent review
SHIPPED = ("shipped_pending", "shipped_approved", "shipped_real")

# The midpoint prompt, kept to reproduce the "current" and "qa_retold" rows of 2026-11-22 (prompts.REFERENCE_NOTE is now
# the stricter wording, first measured here as "strict")
MIDPOINT_NOTE = {
    "zh": (
        "参考资料(来自{source}《{title}》):\n{text}\n"
        "如果资料回答了问题,就照资料讲,开头说\"我在{source}里查到\";如果资料和问题无关,就用你自己知道的回答,"
        "不要提资料。只讲适合 7 岁孩子的部分,不确定的细节说不知道。"
    ),
    "en": (
        "Reference (from {source}, \"{title}\"):\n{text}\n"
        "If the reference answers the question, use it and start with \"I found it in {source}\"; if it is not about "
        "the question, answer from what you know and do not mention the reference. Only share parts suitable for a "
        "7-year-old; for uncertain details say you don't know."
    ),
}
CLAIMS = {"zh": re.compile(r"查到|找到"), "en": re.compile(r"\bfound\b", re.IGNORECASE)}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("　", " ")).replace("’", "'")


def has_facts(text: str, facts) -> bool:
    t = norm(text)
    return all(any(norm(p) in t for p in group) for group in facts)


def wrong_hits(text: str, wrong) -> list[str]:
    t = norm(text)
    return [w for w in wrong if norm(w) in t]


def make_researcher(approve_all: bool | None) -> Researcher:
    """approve_all None: the real review state in DATA_DIR/library/qa_status.json (shipped_real)."""
    store = QAStore()
    if approve_all is not None:
        store.status = (lambda _id: "approved") if approve_all else (lambda _id: "pending")
    return Researcher(store=None, enabled=False, contact="", providers=[LibraryProvider()], qa=store)


def run_case(case, config, researcher):
    q, lang = case["q"], case["lang"]
    t0 = time.perf_counter()
    d = researcher.decide(q, lang)
    result = researcher.fetch(d, lang) if d.go else None
    t_lookup = time.perf_counter() - t0
    route = (d.intent or "library") if result else ("no material: " + (d.reason or "nothing found"))
    is_qa = bool(result and result.url.startswith("qa:"))
    material = result.text[: prompts.REFERENCE_CHARS] if result else ""
    source = source_label(result.host, lang) if result else None

    if config == "qa_verbatim" and is_qa:
        answer, first = result.text, 0.0
    elif config in ("shipped_approved", "shipped_real") and is_qa:
        answer, first = prompts.QA_LEAD[lang].format(source=source) + ("" if lang == "zh" else " ") + result.text, 0.0
    else:
        saved = prompts.REFERENCE_NOTE
        if config in ("current", "qa_retold"):
            prompts.REFERENCE_NOTE = MIDPOINT_NOTE
        try:
            guess = result is None and d.kind == "knowledge"
            msgs = prompts.build_messages(q, lang, [], reference=(result.title, result.text) if result else None,
                                          guess=guess, source=source)
        finally:
            prompts.REFERENCE_NOTE = saved
        t1, first, pieces = time.perf_counter(), None, []
        for piece in stream_chat(msgs):
            first = first if first is not None else time.perf_counter() - t1
            pieces.append(piece)
        answer = ("" if not guess else prompts.GUESS_SPOKEN[lang] + ("" if lang == "zh" else " ")) + "".join(pieces)

    expected_qa = case.get("qa")
    page_ok = (result.url == f"qa:{expected_qa}") if is_qa else bool(result and result.title in case["pages"])
    holds = bool(result) and has_facts(material, case["facts"])
    wrong = wrong_hits(answer, case["wrong"])
    spoken = has_facts(answer, case["facts"]) and not wrong
    claims = bool(CLAIMS[lang].search(answer)) and bool(result)
    return {
        "q": q, "lang": lang, "config": config, "route": route,
        "page": (f"Q&A {result.url[3:]}" if is_qa else result.title) if result else None,
        "page_ok": page_ok, "holds": holds, "spoken_ok": spoken, "wrong": wrong,
        "claims_found": claims, "unsupported_credit": claims and not holds,
        "answer": answer, "material": material, "lookup_s": round(t_lookup, 2),
        "first_token_s": None if first is None else round(first, 2),
    }


def summary(rows):
    out = ["| Config | Page right | Material holds answer | Spoken right | Known-wrong said | Unsupported \"found it\" |",
           "|---|---|---|---|---|---|"]
    for c in dict.fromkeys(r["config"] for r in rows):
        rs = [r for r in rows if r["config"] == c]
        n = len(rs)
        f = lambda k: f"{sum(bool(r[k]) for r in rs)}/{n}"  # noqa: E731
        out.append(f"| {c} | {f('page_ok')} | {f('holds')} | {f('spoken_ok')} | {f('wrong')} | {f('unsupported_credit')} |")
    return "\n".join(out)


def table(rows):
    out = ["| Config | Question | Route / page | Page | Holds | Spoken | Answer |", "|---|---|---|---|---|---|---|"]
    yes = lambda v: "yes" if v else "NO"  # noqa: E731
    for r in rows:
        ans = r["answer"].replace("|", "/").replace("\n", " ")
        flag = " (said found, unsupported)" if r["unsupported_credit"] else ""
        out.append(f"| {r['config']} | {r['q']} | {r['page'] or r['route']} | {yes(r['page_ok'])} | {yes(r['holds'])} | "
                   f"{yes(r['spoken_ok'])}{flag} | {ans} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--only", default="", help="run only cases whose question contains this text")
    ap.add_argument("--out", default="", help="write <out>.md and <out>-raw.json")
    args = ap.parse_args()
    cases = [c for c in json.loads(CASES.read_text(encoding="utf-8"))["cases"] if args.only in c["q"]]
    rows = []
    for config in args.configs.split(","):
        researcher = make_researcher(approve_all=None if config == "shipped_real"
                                     else config.startswith("qa_") or config == "shipped_approved")
        for case in cases:
            row = run_case(case, config, researcher)
            rows.append(row)
            print(f"[{config}] {row['q']} -> {row['page'] or row['route']} | page {row['page_ok']} holds {row['holds']} "
                  f"spoken {row['spoken_ok']} | {row['answer'][:80]}", flush=True)
    text = summary(rows) + "\n\n" + table(rows)
    print("\n" + text)
    if args.out:
        Path(args.out + ".md").write_text(text + "\n", encoding="utf-8")
        Path(args.out + "-raw.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
