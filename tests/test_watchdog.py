from curiosity_pet import watchdog

SETTINGS = {"call_parent": {"telegram": {"bot_token": "x", "chat_ids": {"dad": "1", "mom": "2"}}}}


def run(tmp_path, up, now, sent, settings=SETTINGS):
    return watchdog.run_once(now=now, probe=lambda url: up(url), settings=settings,
                             send=lambda opts, chat, text: sent.append((chat, text)) or True,
                             state_path=tmp_path / "watchdog.json")


def test_one_alert_per_outage_and_one_back_message(tmp_path):
    sent = []
    t = 1_700_000_000.0
    kit_down = lambda url: "8730" not in url
    assert run(tmp_path, kit_down, t, sent) == "down"  # a single failed check (a launchd restart) does not alert
    assert sent == []
    assert run(tmp_path, kit_down, t + 120, sent) == "alerted"
    assert sorted(c for c, _ in sent) == ["1", "2"]
    assert "Kit" in sent[0][1] and "Ollama" not in sent[0][1]
    assert run(tmp_path, kit_down, t + 240, sent) == "down"  # no repeat while still down
    assert len(sent) == 2
    assert run(tmp_path, lambda url: True, t + 600, sent) == "recovered"
    assert len(sent) == 4 and "10" in sent[-1][1]
    assert run(tmp_path, lambda url: True, t + 720, sent) == "up"
    assert len(sent) == 4


def test_a_blip_never_alerts(tmp_path):
    sent = []
    t = 1_700_000_000.0
    run(tmp_path, lambda url: False, t, sent)
    assert run(tmp_path, lambda url: True, t + 120, sent) == "up"
    assert run(tmp_path, lambda url: False, t + 240, sent) == "down"
    assert sent == []


def test_parent_can_turn_it_off(tmp_path):
    sent = []
    off = {"call_parent": {**SETTINGS["call_parent"], "downtime_alert": False}}
    for i in range(3):
        assert run(tmp_path, lambda url: False, 1_700_000_000.0 + i * 120, sent, settings=off) == "off"
    assert sent == []


def test_message_holds_no_child_data():
    text = watchdog.message("down", ["Kit", "Ollama"], 1_700_000_000.0, 1_700_000_300.0)
    assert "Kit" in text and "Ollama" in text
    assert len(text) < 200
