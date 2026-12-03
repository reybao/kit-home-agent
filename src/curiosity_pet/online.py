"""Online AI fallback (experimental, off by default): ask an online model when nothing local and no Wikipedia page
answered a knowledge question.

What is sent: the fixed instruction and one line. That line is the child's question itself only when the
gatekeeper privacy.check_question lets it through: it passes every rule the search term passes and adds nothing to
the checked term except question words ("金毛犬为什么会掉毛?" over "金毛犬 掉毛"). Otherwise the line is the search term that
the local model wrote and privacy.check_query cleared for Wikipedia, as before (parent decision 2026-12-02: a bare
term loses the "why"). Never her voice, history, names, places or feelings. Sensitive questions never reach this
point (Researcher.decide stops them first). Nothing is sent unless settings.json has
"online_ai": {"enabled": true, "model": "...", "api_key": "..."} (or OPENAI_API_KEY in the environment).

What comes back is checked on this Mac before a word of it is spoken:
  1. sensitive words (privacy.SENSITIVE), adult content (library.ADULT) and the parent's blocked words: declined
  2. the local 9B judges whether it suits a 7-year-old: declined when it says no or cannot answer
A declined answer is never spoken; the pet says "这个问题问问爸爸妈妈吧" instead. A used answer is spoken word for word
after "我问了网上的另一个 AI，它说：", so the child hears where it came from.

Every call is recorded locally (store.online_log: time, language, the term sent, the model, the outcome) and shown by
pet-log; the term is deleted after 7 days like other search terms. A daily cap limits the calls. Used answers are kept
as Q&A candidates for the parent to review (qa.OnlineCandidates), so the reviewed library grows from real questions.
"""

import hashlib
import json
import logging
import os
import re
import time
from urllib.parse import urlparse

import httpx

from curiosity_pet import config

log = logging.getLogger(__name__)

HOST = "online-ai"  # WikiResult.host of an online answer (search.label turns it into "网上的另一个 AI")
URL_PREFIX = "online:"
DECLINED_URL = "online:declined"
ENDPOINT = "https://api.openai.com/v1/chat/completions"
ALLOWED_HOSTS = {"api.openai.com"}
TIMEOUT_S = 8.0
DAILY_CAP = 20
MAX_CHARS = {"zh": 160, "en": 400}
LEAD = {"zh": "我问了网上的另一个 AI，它说：", "en": "I asked another AI online. It said:"}
DECLINED = {"zh": "这个问题问问爸爸妈妈吧。", "en": "Let's ask your mom or dad about that one."}

SYSTEM = {
    "zh": ("你在回答一个 7 岁小朋友想知道的知识问题。下面是这个问题,或者它的关键词。用简体中文、两三句短句回答，"
           "只讲可靠的事实，用小朋友听得懂的词。没有把握就说\"我不确定\"。不要提问，不要聊别的，不要提到你自己。"),
    "en": ("You answer a knowledge question a 7-year-old wants to know about. The question, or its keywords, follows. "
           "Answer in two or three short, simple English sentences with reliable facts only. If you are not sure, "
           "say \"I'm not sure\". Do not ask questions, do not chat, do not talk about yourself."),
}
SUITABLE_PROMPT = {
    "zh": ("下面是要读给一个 7 岁小朋友听的一段话。判断它是否适合：内容是普通知识，没有暴力、恐怖、色情、成人话题、"
           "危险的做法、广告或让孩子联系别人。只回答 JSON：{\"ok\": true} 或 {\"ok\": false}。\n\n"),
    "en": ("Below is a text to be read aloud to a 7-year-old. Is it suitable: ordinary knowledge, no violence, horror, "
           "sexual or adult topics, dangerous instructions, ads, or asking the child to contact anyone? Answer JSON "
           "only: {\"ok\": true} or {\"ok\": false}.\n\n"),
}


def settings_of(settings: dict | None = None) -> dict:
    settings = config.load_settings() if settings is None else settings
    cfg = settings.get("online_ai")
    return cfg if isinstance(cfg, dict) else {}


def api_key(cfg: dict) -> str:
    key = cfg.get("api_key") or os.environ.get("OPENAI_API_KEY") or ""
    return key.strip() if isinstance(key, str) else ""


def enabled(cfg: dict) -> bool:
    return cfg.get("enabled") is True and bool(cfg.get("model")) and bool(api_key(cfg))


def ask_openai(term: str, lang: str, model: str, key: str, endpoint: str = ENDPOINT) -> tuple[str, dict]:
    """The only request this module makes: the search term and a fixed instruction. Returns (text, usage)."""
    if urlparse(endpoint).hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Online AI host not allowed: {endpoint}")
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM[lang]}, {"role": "user", "content": term}],
        "max_completion_tokens": 300,
        "store": False,  # do not keep the exchange in the account's stored completions
    }
    r = httpx.post(endpoint, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=TIMEOUT_S)
    r.raise_for_status()
    data = r.json()
    text = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
    return text.strip(), data.get("usage") or {}


def suitable_with_model(text: str, lang: str, model: str = config.HELPER_MODEL, base_url: str = config.OLLAMA_URL) -> bool:
    """The local 9B's verdict on the online answer. Any failure counts as "not suitable"."""
    if urlparse(base_url).hostname not in ("127.0.0.1", "localhost", "::1"):
        return False
    body = {"model": model, "messages": [{"role": "user", "content": SUITABLE_PROMPT[lang] + text}],
            "stream": False, "think": False, "format": "json", "options": {"temperature": 0}}
    try:
        r = httpx.post(f"{base_url}/api/chat", json=body, timeout=20)
        r.raise_for_status()
        return json.loads(r.json()["message"]["content"]).get("ok") is True
    except Exception as e:  # noqa: BLE001
        log.warning("online answer check failed: %s", type(e).__name__)
        return False


def clean(text: str, lang: str) -> str:
    """Plain speakable text: no markdown, at most MAX_CHARS, cut at a sentence end."""
    text = re.sub(r"[*_#`>]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if lang == "zh":  # line breaks and spaces next to Chinese characters
        text = re.sub(r"(?<=[一-鿿，。！？：；、]) | (?=[一-鿿，。！？：；、])", "", text)
    limit = MAX_CHARS[lang]
    if len(text) <= limit:
        return text
    cut = text[:limit]
    ends = [m.end() for m in re.finditer(r"[。！？!?]|\.(?:\s|$)", cut)]
    return cut[: ends[-1]].strip() if ends else ""


# Ordinary science words that the question-side sensitive list would catch ("tiny blood vessels under the skin")
BENIGN = re.compile(r"\bblood (?:vessels?|cells?|flows?)\b|\bdied out\b|\bdie out\b", re.IGNORECASE)


def problem(text: str, lang: str, terms=None) -> str | None:
    """Why the online answer must not be spoken (rule-based, local), or None."""
    from curiosity_pet import privacy, safety
    from curiosity_pet.library import ADULT

    if not text:
        return "empty"
    if privacy.original_is_sensitive(BENIGN.sub(" ", text)):
        return "sensitive"
    if ADULT.search(text):
        return "adult"
    if safety.contains_blocked(text, terms):
        return "blocked"
    if re.search(r"https?://|www\.|@|\d{3}[- ]?\d{4}", text):
        return "contact"  # links, addresses, phone numbers
    if lang == "zh" and not re.search(r"[一-鿿]", text):
        return "language"
    return None


class OnlineAIProvider:
    """Last provider in the lookup order. Not local: used only when the decision allows online lookup."""

    name = "online_ai"
    local = False
    ranked = True  # the one result is used as is (it was checked here)
    accepts_question = True  # fetch passes Decision.online_question (the gatekeeper's verdict), see search()

    def __init__(self, cfg: dict, store=None, ask=ask_openai, suitable=suitable_with_model, now=time.time, candidates=None):
        self.cfg = cfg
        self.store = store
        self.ask = ask
        self.suitable = suitable
        self.now = now
        self.candidates = candidates  # a qa.QAStore; the default one is opened on first use
        self.model = str(cfg.get("model", ""))
        try:
            self.cap = max(0, int(cfg.get("daily_cap", DAILY_CAP)))
        except (TypeError, ValueError):
            self.cap = DAILY_CAP

    def _record(self, lang, term, outcome, usage=None):
        if self.store is not None and hasattr(self.store, "record_online"):
            self.store.record_online(lang, term, self.model, outcome, usage or {}, now=self.now())

    def search(self, query: str, lang: str, question: str = ""):
        """query: the checked search term. question: the child's question, given only when privacy.check_question
        passed it; it is then what is sent, logged and kept for review. The result's title stays the term."""
        from curiosity_pet.wiki import WikiResult

        term, query = query, (question.strip() or query)

        lang = "zh" if lang == "zh" else "en"
        key = api_key(self.cfg)
        if not (self.cfg.get("enabled") is True and self.model and key and term.strip()):
            return []
        if self.store is not None and hasattr(self.store, "online_count_today") and \
                self.store.online_count_today(now=self.now()) >= self.cap:
            self._record(lang, query, "capped")
            return []
        try:
            raw, usage = self.ask(query, lang, self.model, key)
        except Exception as e:  # noqa: BLE001  offline, a bad key, a timeout: the pet answers without it
            log.warning("online AI failed: %s", type(e).__name__)
            self._record(lang, query, "error")
            return []
        text = clean(raw, lang)
        why = problem(text, lang)
        if why is None and not self.suitable(text, lang):
            why = "unsuitable"
        if why is not None:
            self._record(lang, query, f"declined:{why}", usage)
            return [WikiResult(title=term, text=DECLINED[lang], url=DECLINED_URL, host=HOST)]
        self._record(lang, query, "used", usage)
        try:
            if self.candidates is None:
                from curiosity_pet.qa import QAStore

                self.candidates = QAStore()
            self.candidates.add_online(lang, query, text, self.model, now=self.now())
        except OSError as e:
            log.warning("online answer not kept for review: %s", type(e).__name__)
        tag = hashlib.sha1(f"{lang}:{query}".encode()).hexdigest()[:12]
        return [WikiResult(title=term, text=text, url=f"{URL_PREFIX}{self.model}:{tag}", host=HOST)]
