"""Reviewed child Q&A: short answers to the questions a 7-year-old asks, written offline by a large model and approved
by the parent before the child hears them (RULES.md "Knowledge base", source priority 1).

Seed files live in the repo (data/qa_zh.json, data/qa_en.json). The parent's verdicts live outside git in
DATA_DIR/library/qa_status.json (with any answer text or extra phrasings the parent wrote; the seed is never changed),
so every family reviews its own copy. Every entry starts as "pending" and is never
served until approved; a rejected entry is never served. Approvals take effect at once (the status file is re-read
when it changes), with no rebuild and no server restart.

Online candidates: an answer from the online AI fallback (online.py) that passed the local checks and was spoken is
also saved, pending, to DATA_DIR/library/qa_online.json (outside git; the question is the checked search term, never
the child's words). The review page lists these first; once approved, the same question is answered from here, offline.

Kinds:
  qa           a question and its answer ("为什么天空是蓝色的?")
  poem_note    the meaning of a primary-school poem, attached when the child asks what a poem means
  idiom_story  the story of an idiom in kid words, attached when the child asks for it

Review:  uv run pet-review    (web page on this Mac only, http://127.0.0.1:8732: approve, edit the answer, add phrasings)
         uv run pet-library qa stats | list [--status pending] [--lang zh] [--kind qa] | show ID
         uv run pet-library qa review [--lang zh]      (one entry at a time: a = approve, r = reject, s = skip, q = quit)
         uv run pet-library qa approve ID... | reject ID...
"""

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from curiosity_pet import config

SEED_DIR = Path(__file__).parent / "data"
STATUS_PATH = config.DATA_DIR / "library" / "qa_status.json"
STATUSES = ("pending", "approved", "rejected")

# Question words and particles that every child question shares; removed before comparing questions
ZH_FILLER = re.compile(r"为什么|为啥|怎么样|怎么|什么|是不是|有没有|能不能|会不会|我想知道|我想问你|我问你|问你|请问|你知道|告诉我|你说|那么|"
                       r"一下|吗|呢|呀|啊|吧|嘛|了|的|是|会|要|能|都|还|那")
EN_STOP = {"why", "what", "how", "who", "where", "when", "which", "do", "does", "did", "is", "are", "was", "were", "a", "an", "the",
           "to", "of", "in", "on", "at", "for", "and", "or", "it", "its", "they", "them", "their", "we", "our", "you", "your", "i",
           "me", "my", "can", "could", "would", "will", "be", "so", "that", "this", "there", "have", "has", "get", "gets", "make",
           "makes", "tell", "about", "really", "please", "know"}


@dataclass
class QA:
    id: str
    lang: str
    q: str
    a: str
    kind: str = "qa"
    topic: str = ""
    alt: list = field(default_factory=list)
    ref: str = ""  # poem title or idiom for notes
    check: str = ""  # what the answer rests on, for the reviewer


ZH_STOP = set("为什么 为啥 什么 怎么 怎么样 是不是 有没有 能不能 会不会 可不可以 为何 如何 哪里 哪儿 吗 呢 呀 啊 吧 嘛 了 的 地 得 "
              "是 会 要 能 都 还 那 那么 这 这个 那个 一个 个 些 我 你 他 她 它 我们 你们 他们 想 问 知道 请问 告诉 说 一下 "
              "有 在 和 跟 就 也 又 很 太 可以 为 被 把 让 到 去 来 着 过 呢 么 啦 哦 嗯".split())
_jieba = None
# Who is asking, not what: "小朋友为什么要换牙?" asks "为什么会换牙?" (measured: these words blocked the match)
GENERIC_ZH = re.compile("小朋友|小孩子|小孩|孩子|儿童|小宝宝|宝宝|大家|人们")


def _zh_tokens(text: str) -> set:
    """Content words of a Chinese question (jieba's fine-grained cut, question words and particles removed)."""
    global _jieba
    if _jieba is None:
        import logging

        import jieba

        jieba.setLogLevel(logging.ERROR)
        _jieba = jieba
    han = re.sub(r"[^\u4e00-\u9fff]", " ", GENERIC_ZH.sub(" ", text))
    han = re.sub(r"([\u4e00-\u9fff])\1", r"\1", han)  # child talk doubles words: 蓝蓝的 -> 蓝的
    return {w for w in _jieba.cut_for_search(han) if w.strip() and w not in ZH_STOP}


def _stem(w: str) -> str:
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and not w.endswith("ss"):
            w = w[: len(w) - len(suf)] + rep
            break
    if w.endswith("y") and len(w) > 4:  # windy -> wind, cloudy -> cloud, rainy -> rain
        w = w[:-1]
    return w


def _en_words(text: str) -> set:
    out = set()
    for w in re.findall(r"[a-z']+", text.lower()):
        w = w.replace("'s", "").strip("'")
        if len(w) > 2 and w not in EN_STOP:
            out.add(_stem(w))
    return out


def similarity(child: str, phrase: str, lang: str) -> float:
    """Overlap of the content words of the child's question and a stored one, counted both ways (Dice): words the
    child adds count against the match, so "星星为什么会眨眼睛?" does not match "为什么要眨眼睛?" (people blinking).
    One shared word is enough only when both questions are that short ("为什么打雷?")."""
    a, b = (_zh_tokens(child), _zh_tokens(phrase)) if lang == "zh" else (_en_words(child), _en_words(phrase))
    shared = len(a & b)
    if not a or not b or shared == 0 or (shared == 1 and max(len(a), len(b)) > 2):
        return 0.0
    return 2 * shared / (len(a) + len(b))


def char_similarity(child: str, phrase: str) -> float:
    """Dice over the characters of the content words, for Chinese: "天为什么是蓝的" and "为什么天空是蓝色的?" share no
    word (天/天空, 蓝/蓝色) but two characters. Only proposes candidates; the local model still judges them."""
    a = set("".join(_zh_tokens(child)))
    b = set("".join(_zh_tokens(phrase)))
    shared = len(a & b)
    return 2 * shared / (len(a) + len(b)) if shared >= 2 else 0.0


CHAR_WEIGHT = 0.9  # a character match never counts as exact (exact needs 1.0), so it always goes to the judge


class QAStore:
    def __init__(self, seed_dir: Path = SEED_DIR, status_path: Path = STATUS_PATH, online_path: Path | None = None):
        self.seed_dir = Path(seed_dir)
        self.status_path = Path(status_path)
        self.online_path = Path(online_path) if online_path else self.status_path.parent / "qa_online.json"
        self._entries: dict[str, QA] | None = None
        self._status: dict = {}
        self._status_mtime = None

    # ---------- loading ----------

    def entries(self) -> dict[str, QA]:
        if self._entries is None:
            self._entries = {}
            for lang in ("zh", "en"):
                path = self.seed_dir / f"qa_{lang}.json"
                if not path.exists():
                    continue
                for e in json.loads(path.read_text(encoding="utf-8")):
                    qa = QA(id=e["id"], lang=lang, q=e["q"], a=e["a"], kind=e.get("kind", "qa"), topic=e.get("topic", ""),
                            alt=list(e.get("alt", [])), ref=e.get("ref", ""), check=e.get("check", ""))
                    self._entries[qa.id] = qa
            for e in self._online():
                self._entries[e["id"]] = QA(id=e["id"], lang=e["lang"], q=e["q"], a=e["a"], topic="online",
                                            check=e.get("check", ""))
        return self._entries

    def _online(self) -> list:
        try:
            data = json.loads(self.online_path.read_text(encoding="utf-8"))
            return [e for e in data if isinstance(e, dict) and {"id", "lang", "q", "a"} <= set(e)]
        except (OSError, ValueError):
            return []

    def add_online(self, lang: str, q: str, a: str, model: str, now=None) -> str | None:
        """Keep a used online answer as a pending candidate for review. Returns its id, or None if already there."""
        import hashlib

        qa_id = f"{lang}-online-{hashlib.sha1(q.encode()).hexdigest()[:10]}"
        if qa_id in self.entries():
            return None
        day = time.strftime("%Y-%m-%d", time.localtime(now or time.time()))
        entry = {"id": qa_id, "lang": lang, "q": q, "a": a,
                 "check": f"Answer from the online AI ({model}) on {day}, spoken after the local checks; not reviewed yet"}
        data = self._online() + [entry]
        self.online_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.online_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.online_path)
        self._entries[qa_id] = QA(id=qa_id, lang=lang, q=q, a=a, topic="online", check=entry["check"])
        return qa_id

    def _statuses(self) -> dict:
        try:
            mtime = self.status_path.stat().st_mtime
        except FileNotFoundError:
            self._status, self._status_mtime = {}, None
            return self._status
        if mtime != self._status_mtime:
            try:
                self._status = json.loads(self.status_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self._status = {}
            self._status_mtime = mtime
        return self._status

    def status(self, qa_id: str) -> str:
        return self._statuses().get(qa_id, {}).get("status", "pending")

    def reviewer(self, qa_id: str) -> str | None:
        """Who approved or rejected the entry; decisions recorded before the field existed were the parent's."""
        record = self._statuses().get(qa_id, {})
        return record.get("by", "parent") if record.get("status") in ("approved", "rejected") else None

    def set_status(self, ids, status: str, by: str = "parent") -> int:
        """by: who decided ("parent", or "assistant" when the parent delegated the review); reports count them apart."""
        assert status in STATUSES
        known = self.entries()
        data = dict(self._statuses())
        n = 0
        for qa_id in ids:
            if qa_id not in known:
                continue
            record = {k: v for k, v in data.get(qa_id, {}).items() if k in ("a", "alt", "drop_alt")}  # edits stay
            if status != "pending" or record:
                data[qa_id] = {**record, "status": status, "by": by, "at": time.strftime("%Y-%m-%d %H:%M")}
            else:
                data.pop(qa_id, None)
            n += 1
        self._write(data)
        return n

    def edit(self, qa_id: str, a: str | None = None, alt: list | None = None, drop_alt: list | None = None) -> bool:
        """The parent's own answer text and extra phrasings for an entry, kept in the status file (the seed in the repo
        is never changed). An empty answer or the seed's own text removes the edit."""
        seed = self.entries().get(qa_id)
        if seed is None:
            return False
        data = dict(self._statuses())
        record = dict(data.get(qa_id, {"status": "pending"}))
        if a is not None:
            a = a.strip()
            if a and a != seed.a:
                record["a"] = a
            else:
                record.pop("a", None)
        if alt is not None:
            extra = [x.strip() for x in alt if x.strip() and x.strip() not in seed.alt and x.strip() != seed.q]
            if extra:
                record["alt"] = list(dict.fromkeys(extra))
            else:
                record.pop("alt", None)
        if drop_alt is not None:  # seed phrasings that ask something else (they made wrong matches)
            drop = [x for x in drop_alt if x in seed.alt]
            if drop:
                record["drop_alt"] = drop
            else:
                record.pop("drop_alt", None)
        record["at"] = time.strftime("%Y-%m-%d %H:%M")
        data[qa_id] = record
        self._write(data)
        return True

    def _write(self, data: dict) -> None:
        self.status_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.status_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.status_path)
        self._status_mtime = None

    def effective(self, qa_id: str) -> QA | None:
        """The entry as the child hears it: the parent's answer text and extra phrasings applied."""
        from dataclasses import replace

        e = self.entries().get(qa_id)
        if e is None:
            return None
        record = self._statuses().get(qa_id, {})
        if not record.get("a") and not record.get("alt") and not record.get("drop_alt"):
            return e
        kept = [x for x in e.alt if x not in record.get("drop_alt", [])]
        return replace(e, a=record.get("a") or e.a, alt=[*kept, *record.get("alt", [])])

    def approved(self, lang: str | None = None, kind: str | None = None) -> list[QA]:
        return [self.effective(e.id) for e in self.entries().values()
                if (lang is None or e.lang == lang) and (kind is None or e.kind == kind) and self.status(e.id) == "approved"]

    # ---------- use ----------

    def candidates(self, question: str, lang: str, floor: float = 0.4, k: int = 3) -> list[tuple[float, QA]]:
        scored = []
        for e in self.approved(lang, "qa"):
            score = max(similarity(question, p, lang) for p in [e.q, *e.alt])
            if lang == "zh" and score < floor:
                score = max(score, CHAR_WEIGHT * max(char_similarity(question, p) for p in [e.q, *e.alt]))
            if score >= floor:
                scored.append((score, e))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]

    def match(self, question: str, lang: str, judge=None) -> QA | None:
        """The approved Q&A entry the child's question asks, or None.

        Word overlap alone confuses questions with the same words and a different meaning ("冰为什么会化?" and "水为什么
        会结冰?", 21% wrong in a leave-one-out test), so it only proposes up to three candidates. An exact match (all
        content words the same, no close second) is used directly; otherwise the local model picks the candidate that
        asks the same thing, or none. Without a judge only exact matches count."""
        cands = self.candidates(question, lang)
        if not cands:
            return None
        top, second = cands[0][0], cands[1][0] if len(cands) > 1 else 0.0
        if top >= 0.999 and second < 0.6:
            return cands[0][1]
        if judge is None:
            return None
        try:
            pick = judge(question, [e.q for _, e in cands], lang)
        except Exception:  # noqa: BLE001  a failed judge only means "no reviewed answer"
            return None
        return cands[pick - 1][1] if isinstance(pick, int) and 1 <= pick <= len(cands) else None

    def note(self, ref: str, kind: str, lang: str = "zh", first_line: str = "") -> QA | None:
        """The approved note for a poem or idiom (when two poems share a title, the one naming the first line)."""
        cands = [e for e in self.approved(lang, kind) if e.ref == ref]
        if len(cands) > 1 and first_line:
            cands = [e for e in cands if first_line[:4] in e.q + " ".join(e.alt)] or cands
        return cands[0] if cands else None


JUDGE_PROMPT = {
    "zh": "孩子的问题:{q}\n候选问题:\n{c}\n哪一个候选和孩子问的是同一个问题(意思一样,同一个答案就能回答)?都不是就写0。只输出 JSON:{{\"same\": 编号}}",
    "en": "The child's question: {q}\nCandidate questions:\n{c}\nWhich candidate asks the same thing (one answer fits both)? "
          "Write 0 if none. Output JSON only: {{\"same\": number}}",
}


def judge_with_model(question: str, candidates: list[str], lang: str) -> int:
    """Local model: which candidate question means the same as the child's (1-based), 0 for none."""
    import httpx

    from urllib.parse import urlparse

    from curiosity_pet.llm import LOCAL_HOSTS

    if urlparse(config.OLLAMA_URL).hostname not in LOCAL_HOSTS:
        return 0
    listing = "\n".join(f"{i}. {c}" for i, c in enumerate(candidates, 1))
    body = {"model": config.HELPER_MODEL, "messages": [{"role": "user", "content": JUDGE_PROMPT[lang].format(q=question, c=listing)}],
            "stream": False, "think": False, "format": "json", "options": {"temperature": 0}}
    r = httpx.post(f"{config.OLLAMA_URL}/api/chat", json=body, timeout=20)
    r.raise_for_status()
    value = json.loads(r.json()["message"]["content"]).get("same", 0)
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


# ---------- review CLI (pet-library qa ...) ----------

def _line(e: QA, status: str) -> str:
    return f"{e.id:<12} {status:<9} {e.kind:<11} {e.topic:<10} {e.q}"


def cli(argv: list[str]) -> None:
    import argparse

    ap = argparse.ArgumentParser(prog="pet-library qa", description="Review the child Q&A library")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stats")
    ls = sub.add_parser("list")
    ls.add_argument("--status", choices=STATUSES)
    ls.add_argument("--lang", choices=["zh", "en"])
    ls.add_argument("--kind", choices=["qa", "poem_note", "idiom_story"])
    ls.add_argument("--limit", type=int, default=0)
    sh = sub.add_parser("show")
    sh.add_argument("ids", nargs="+")
    for name in ("approve", "reject", "reset"):
        p = sub.add_parser(name, help=f"mark entries {name}d" if name != "reset" else "mark entries pending again")
        p.add_argument("ids", nargs="+")
    rv = sub.add_parser("review", help="go through pending entries one by one")
    rv.add_argument("--lang", choices=["zh", "en"])
    rv.add_argument("--kind", choices=["qa", "poem_note", "idiom_story"])
    args = ap.parse_args(argv)
    store = QAStore()
    entries = store.entries()

    if args.cmd == "stats":
        counts: dict = {}
        for e in entries.values():
            key = (e.lang, e.kind, store.status(e.id))
            counts[key] = counts.get(key, 0) + 1
        print(f"{len(entries)} entries ({store.status_path})")
        for (lang, kind, status), n in sorted(counts.items()):
            print(f"  {lang} {kind:<11} {status:<9} {n}")
    elif args.cmd == "list":
        rows = [e for e in entries.values() if (not args.lang or e.lang == args.lang) and (not args.kind or e.kind == args.kind)
                and (not args.status or store.status(e.id) == args.status)]
        for e in rows[: args.limit or None]:
            print(_line(e, store.status(e.id)))
        print(f"({len(rows)} entries)")
    elif args.cmd == "show":
        for qa_id in args.ids:
            e = entries.get(qa_id)
            if not e:
                print(f"{qa_id}: not found")
                continue
            print(f"{e.id} [{store.status(e.id)}] {e.kind} {e.topic} {e.ref}\n  Q: {e.q}\n  also: {' / '.join(e.alt)}\n  A: {e.a}\n  basis: {e.check}\n")
    elif args.cmd in ("approve", "reject", "reset"):
        status = {"approve": "approved", "reject": "rejected", "reset": "pending"}[args.cmd]
        ids = [i for i in args.ids if i in entries]
        missing = [i for i in args.ids if i not in entries]
        print(f"{store.set_status(ids, status)} marked {status}" + (f"; not found: {' '.join(missing)}" if missing else ""))
    elif args.cmd == "review":
        todo = [e for e in entries.values() if store.status(e.id) == "pending"
                and (not args.lang or e.lang == args.lang) and (not args.kind or e.kind == args.kind)]
        print(f"{len(todo)} pending. a = approve, r = reject, s = skip, q = quit")
        for e in todo:
            print(f"\n{e.id} {e.kind} {e.topic} {e.ref}\n  Q: {e.q}\n  A: {e.a}\n  basis: {e.check}")
            choice = input("  [a/r/s/q] > ").strip().lower()
            if choice == "q":
                break
            if choice in ("a", "r"):
                store.set_status([e.id], "approved" if choice == "a" else "rejected")
