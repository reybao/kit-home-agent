"""Online AI fallback (online.py): off by default, sends the gated question or else the checked search term, checks the answer locally,
says where it came from, logs every call locally, and keeps a daily cap."""

import time

import numpy as np

from curiosity_pet import lookup, online, pipeline, search
from curiosity_pet.lookup import Researcher
from curiosity_pet.pipeline import Pet
from curiosity_pet.qa import QAStore
from curiosity_pet.store import LOG_RETENTION_S, Store

CFG = {"enabled": True, "model": "test-model", "api_key": "sk-test", "daily_cap": 2}


class FakeAsk:
    def __init__(self, text="金毛犬的毛会一直长,旧毛掉了新毛长出来。春天和秋天掉得最多。"):
        self.text = text
        self.calls = []

    def __call__(self, term, lang, model, key):
        self.calls.append((term, lang, model))
        return self.text, {"prompt_tokens": 40, "completion_tokens": 30}


def provider(tmp_path, ask=None, suitable=lambda text, lang: True, cfg=CFG):
    store = Store(tmp_path / "pet.db")
    qa = QAStore(seed_dir=tmp_path / "seeds", status_path=tmp_path / "qa_status.json")
    return online.OnlineAIProvider(cfg, store=store, ask=ask or FakeAsk(), suitable=suitable, candidates=qa), store


def test_used_answers_become_pending_review_candidates_listed_first(tmp_path):
    p, _ = provider(tmp_path)
    p.search("金毛犬 掉毛", "zh")
    p.search("金毛犬 掉毛", "zh")  # the same term again: kept once
    qa = QAStore(seed_dir=tmp_path / "seeds", status_path=tmp_path / "qa_status.json")  # a fresh read of the file
    [e] = [e for e in qa.entries().values() if e.topic == "online"]
    assert e.q == "金毛犬 掉毛" and qa.status(e.id) == "pending" and "online AI" in e.check
    assert qa.match("金毛犬 掉毛", "zh") is None  # not served before the parent approves it
    from collections import Counter

    from curiosity_pet.review import priority

    assert priority(qa, Counter(), [])[0] == e.id
    qa.set_status([e.id], "approved")
    assert qa.match("金毛犬 掉毛", "zh").id == e.id


def test_off_by_default_and_needs_model_and_key(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert not online.enabled({})
    assert not online.enabled({"enabled": True, "model": "m"})  # no key
    assert not online.enabled({"enabled": True, "api_key": "k"})  # no model
    assert online.enabled({"enabled": True, "model": "m", "api_key": "k"})
    names = [p.name for p in search.from_settings({}, contact="c", library_path=tmp_path / "none.db")]
    assert "online_ai" not in names
    on = search.from_settings({"online_ai": CFG}, contact="c", library_path=tmp_path / "none.db")
    assert [p.name for p in on][-1] == "online_ai"  # always last, after Wikipedia


def test_only_the_search_term_is_sent_and_every_call_is_logged(tmp_path):
    ask = FakeAsk()
    p, store = provider(tmp_path, ask=ask)
    [r] = p.search("金毛犬 掉毛", "zh")
    assert ask.calls == [("金毛犬 掉毛", "zh", "test-model")]
    assert r.host == online.HOST and r.url.startswith(online.URL_PREFIX) and r.url != online.DECLINED_URL
    row = store.recent_online()[0]
    assert (row["query"], row["outcome"], row["tokens_in"], row["tokens_out"]) == ("金毛犬 掉毛", "used", 40, 30)


def test_request_body_holds_only_the_fixed_instruction_and_the_term(monkeypatch):
    sent = {}

    class R:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "答案。"}}], "usage": {}}

    def post(url, json=None, headers=None, timeout=None):
        sent.update(url=url, body=json)
        return R()

    monkeypatch.setattr(online.httpx, "post", post)
    online.ask_openai("彩虹 形成", "zh", "m", "k")
    assert sent["url"] == online.ENDPOINT
    assert sent["body"]["messages"] == [{"role": "system", "content": online.SYSTEM["zh"]}, {"role": "user", "content": "彩虹 形成"}]
    assert sent["body"]["store"] is False
    try:
        online.ask_openai("x", "zh", "m", "k", endpoint="https://example.com/v1")
        raise AssertionError("another host must be refused")
    except ValueError:
        pass


def test_unsuitable_answers_are_declined_and_never_spoken(tmp_path):
    for text, why in [("战争的时候很多人死了。", "sensitive"), ("这本杂志的封面很性感。", "adult"),
                      ("更多内容请看 www.example.com。", "contact"), ("It is a bird.", "language")]:
        p, store = provider(tmp_path, ask=FakeAsk(text), cfg={**CFG, "daily_cap": 99})
        [r] = p.search("某个 问题", "zh")
        assert r.url == online.DECLINED_URL and r.text == online.DECLINED["zh"]
        assert store.recent_online()[0]["outcome"] == f"declined:{why}"
    p, store = provider(tmp_path, suitable=lambda text, lang: False, cfg={**CFG, "daily_cap": 99})  # the local 9B says no
    [r] = p.search("金毛犬 掉毛", "zh")
    assert r.url == online.DECLINED_URL and store.recent_online()[0]["outcome"] == "declined:unsuitable"


def test_daily_cap_and_errors(tmp_path):
    ask = FakeAsk()
    p, store = provider(tmp_path, ask=ask)
    assert p.search("a b", "zh") and p.search("c d", "zh")
    assert p.search("e f", "zh") == [] and len(ask.calls) == 2  # third call today: not sent
    assert store.recent_online()[0]["outcome"] == "capped"

    def broken(*a):
        raise TimeoutError

    (tmp_path / "x").mkdir()
    p2, store2 = provider(tmp_path / "x", ask=broken)
    assert p2.search("a b", "en") == [] and store2.recent_online()[0]["outcome"] == "error"


def test_online_log_is_deleted_after_7_days(tmp_path):
    store = Store(tmp_path / "pet.db")
    old = time.time() - LOG_RETENTION_S - 10
    store.record_online("zh", "金毛犬 掉毛", "m", "used", now=old)
    store.purge()
    assert store.recent_online() == []


def test_long_answers_are_cut_at_a_sentence_end():
    text = "月亮绕着地球转。" * 40
    out = online.clean(text, "zh")
    assert len(out) <= online.MAX_CHARS["zh"] and out.endswith("。")
    assert online.clean("**Bees** make honey.\n\nThey live in hives.", "en") == "Bees make honey. They live in hives."


class FakeTTS:
    def __init__(self):
        self.spoken = []

    def synthesize(self, text, lang):
        self.spoken.append(text)
        return np.zeros(10, dtype=np.float32)


class FakePlayer:
    def play(self, audio, text=None, on_start=None):
        pass


def pet_with(monkeypatch, result):
    def no_model(msgs):
        raise AssertionError("the model must not retell the online answer")

    monkeypatch.setattr(pipeline, "stream_chat", no_model)
    r = Researcher(store=None, enabled=True, contact="c", rewrite=lambda q, lang: {}, providers=[], qa_judge=None)
    monkeypatch.setattr(r, "decide", lambda q, lang: lookup.Decision(True, "", query="金毛犬 掉毛", kind="knowledge"))
    monkeypatch.setattr(r, "fetch", lambda d, lang: result)
    tts = FakeTTS()
    return Pet(asr=None, tts=tts, player=FakePlayer(), researcher=r), tts


def test_used_answer_is_spoken_with_its_source(monkeypatch):
    from curiosity_pet.wiki import WikiResult

    res = WikiResult(title="金毛犬 掉毛", text="金毛犬换毛的时候会掉很多毛。", url="online:test-model:abc", host=online.HOST)
    pet, tts = pet_with(monkeypatch, res)
    turn = pet.answer("金毛犬为什么掉毛?")
    assert turn.route == "online" and turn.answer == online.LEAD["zh"] + res.text
    assert turn.source == "网上的另一个 AI: 金毛犬 掉毛"
    assert "网上的另一个 AI" in "".join(tts.spoken)


def test_declined_answer_says_ask_your_parents(monkeypatch):
    from curiosity_pet.wiki import WikiResult

    res = WikiResult(title="x y", text=online.DECLINED["zh"], url=online.DECLINED_URL, host=online.HOST)
    pet, tts = pet_with(monkeypatch, res)
    turn = pet.answer("金毛犬为什么掉毛?")
    assert turn.route == "online" and turn.answer == online.DECLINED["zh"]
    assert "网上" not in "".join(tts.spoken)


def test_ordinary_science_words_are_not_declined():
    text = "When your fingers stay in water, tiny blood vessels under the skin get narrower."
    assert online.problem(text, "en") is None
    assert online.problem("Many people were hurt and there was blood everywhere.", "en") == "sensitive"


def test_the_question_is_sent_only_when_the_gatekeeper_passed_it(tmp_path):
    ask = FakeAsk()
    p, store = provider(tmp_path, ask=ask, cfg={**CFG, "daily_cap": 5})
    [r] = p.search("金毛犬 掉毛", "zh", question="金毛犬为什么会掉毛？")
    assert ask.calls[-1][0] == "金毛犬为什么会掉毛？"  # what left the machine
    assert r.title == "金毛犬 掉毛"  # the source line still shows the term
    p.search("金毛犬 掉毛", "zh")  # no question given: the term, as before
    assert ask.calls[-1][0] == "金毛犬 掉毛"
    sent = [row[0] for row in store.db.execute("SELECT query FROM online_log ORDER BY id")]
    assert sent == ["金毛犬为什么会掉毛？", "金毛犬 掉毛"]  # the log shows exactly what was sent


def test_decision_carries_the_question_only_past_the_gate():
    def rewrite(question, lang):
        return {"kind": "knowledge", "topic": "animals", "query": "金毛犬 掉毛"}

    r = Researcher(store=None, enabled=True, contact="pet@example.org", rewrite=rewrite,
                   search=lambda q, lang, contact=None: None)
    assert r.decide("金毛犬为什么会掉毛？", "zh").online_question == "金毛犬为什么会掉毛？"
    d = r.decide("小美家的金毛犬为什么会掉毛？", "zh")
    assert d.go and d.query == "金毛犬 掉毛" and d.online_question == ""  # the name stays home; the term still goes


def test_fetch_hands_the_question_to_the_online_provider_only(tmp_path):
    ask = FakeAsk()
    p, _ = provider(tmp_path, ask=ask)
    seen = []

    class Wiki:
        name, local, ranked = "wiki", False, True

        def search(self, query, lang):
            seen.append(query)
            return []

    r = Researcher(store=None, enabled=True, contact="pet@example.org", rewrite=lambda q, lang: {})
    r.providers = [Wiki(), p]
    d = lookup.Decision(True, "", query="金毛犬 掉毛", topic="animals", kind="knowledge", online_question="金毛犬为什么会掉毛？")
    assert r.fetch(d, "zh").url.startswith(online.URL_PREFIX)
    assert seen == ["金毛犬 掉毛"]  # Wikipedia still gets the term only
    assert ask.calls[-1][0] == "金毛犬为什么会掉毛？"
