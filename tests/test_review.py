"""Parent review page: only this Mac can open it, edits reach the child's answers, and her own questions come first."""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from curiosity_pet.qa import QAStore
from curiosity_pet.review import create_app, priority

SEED_ZH = [
    {"id": "zh-qa-001", "kind": "qa", "topic": "light", "q": "为什么天空是蓝色的?", "alt": ["天为什么是蓝的?"],
     "a": "蓝光最容易被空气弹来弹去。", "check": "Rayleigh scattering"},
    {"id": "zh-qa-002", "kind": "qa", "topic": "weather", "q": "为什么会打雷?", "alt": [], "a": "闪电让空气猛地变热。", "check": "c"},
    {"id": "zh-qa-003", "kind": "qa", "topic": "weather", "q": "为什么会下雨?", "alt": [], "a": "云里的小水滴变大落下来。", "check": "c"},
    {"id": "zh-qa-004", "kind": "qa", "topic": "animals", "q": "长颈鹿的脖子为什么那么长?", "alt": [], "a": "能吃到高处的叶子。", "check": "c"},
]


@pytest.fixture()
def world(tmp_path):
    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "qa_zh.json").write_text(json.dumps(SEED_ZH, ensure_ascii=False), encoding="utf-8")
    (seed / "qa_en.json").write_text("[]", encoding="utf-8")
    store = QAStore(seed, tmp_path / "qa_status.json")
    db = tmp_path / "pet.db"
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE turns (question TEXT, lang TEXT)")
        c.execute("CREATE TABLE unanswered (question TEXT, lang TEXT)")
        c.execute("INSERT INTO turns VALUES ('长颈鹿脖子为什么那么长', 'zh')")
    client = TestClient(create_app(store, db, evaluated=["zh-qa-002"]), base_url="http://127.0.0.1:8732")
    return store, client


def test_child_questions_come_first_then_evaluated_then_topics(world):
    store, client = world
    ids = [e["id"] for e in client.get("/api/entries").json()["entries"]]
    assert ids[:2] == ["zh-qa-004", "zh-qa-002"]
    assert set(ids) == {e["id"] for e in SEED_ZH}
    assert client.get("/api/entries").json()["entries"][0]["asked"] is True


def test_round_robin_over_topics():
    class S:
        def entries(self):
            from curiosity_pet.qa import QA

            return {f"x{i}": QA(id=f"x{i}", lang="zh", q="q", a="a", topic=t) for i, t in enumerate("aabbc")}

    from collections import Counter

    assert priority(S(), Counter(), []) == ["x0", "x2", "x4", "x1", "x3"]


def test_the_ipad_address_cannot_open_the_page(world):
    store, _ = world
    ipad = TestClient(create_app(store, store.status_path.parent / "none.db", evaluated=[]),
                      base_url="https://ryomas-mac-mini.tail7d1f11.ts.net")
    assert ipad.get("/").status_code == 400
    assert ipad.get("/api/entries").status_code == 400


def test_another_website_cannot_change_answers(world):
    store, client = world
    r = client.post("/api/entries/zh-qa-001", json={"status": "approved"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403 and store.status("zh-qa-001") == "pending"


def test_approving_an_edited_answer_is_what_the_child_hears(world):
    store, client = world
    r = client.post("/api/entries/zh-qa-001", json={"status": "approved", "a": "阳光里的蓝光被空气撞得到处跑。", "alt": ["天怎么是蓝蓝的"]},
                    headers={"Origin": "http://127.0.0.1:8732"})
    assert r.status_code == 200 and r.json()["edited"] and r.json()["status"] == "approved"
    hit = store.match("天怎么是蓝蓝的", "zh")  # the parent's extra phrasing
    assert hit.id == "zh-qa-001" and hit.a == "阳光里的蓝光被空气撞得到处跑。"
    seed = json.loads((store.seed_dir / "qa_zh.json").read_text(encoding="utf-8"))
    assert seed[0]["a"] == "蓝光最容易被空气弹来弹去。"  # the seed in the repo is untouched


def test_edits_survive_status_changes_and_reset_restores_the_seed(world):
    store, client = world
    client.post("/api/entries/zh-qa-002", json={"status": "approved", "a": "新的答案。"})
    client.post("/api/entries/zh-qa-002", json={"status": "pending"})
    assert store.effective("zh-qa-002").a == "新的答案。" and store.status("zh-qa-002") == "pending"
    assert store.approved("zh") == []  # pending is never served, edited or not
    client.post("/api/entries/zh-qa-002", json={"a": ""})  # an empty answer goes back to the seed text
    assert store.effective("zh-qa-002").a == "闪电让空气猛地变热。"


def test_rejected_entries_are_not_served(world):
    store, client = world
    client.post("/api/entries/zh-qa-003", json={"status": "rejected"})
    assert store.match("为什么会下雨?", "zh") is None
    counts = client.get("/api/entries").json()["counts"]
    assert counts["rejected"] == 1 and counts["pending"] == 3
