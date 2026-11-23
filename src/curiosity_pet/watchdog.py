"""Downtime alert: tells the parents on Telegram when Kit stops answering on the Mac mini, and when it is back.

    uv run pet-watchdog            # one check; launchd runs it every 2 minutes (scripts/launchd/...watchdog...)
    uv run pet-watchdog --dry-run  # print what would be sent, send nothing

A separate job from the server, so it still runs when the server has crashed or hangs. The message holds no child
data: only that the service is down or back, since when, and which part (Kit, Ollama). It uses the parents' Telegram
settings from settings.json ("call_parent"), and "call_parent": {"downtime_alert": false} turns it off.

One alert per outage: after DOWN_CHECKS failed checks in a row (so a restart by launchd does not alert), then a single
"back" message when the service answers again. State is kept in DATA_DIR/watchdog.json.
"""

import json
import time
from pathlib import Path

import httpx

from curiosity_pet import call_parent, config

CHECKS = {"Kit": "http://127.0.0.1:8730/", "Ollama": "http://127.0.0.1:11434/api/tags"}
DOWN_CHECKS = 2  # with a 2-minute interval: alert after about 4 minutes down
TIMEOUT_S = 10


def probe(url: str, client: httpx.Client | None = None) -> bool:
    try:
        r = (client or httpx).get(url, timeout=TIMEOUT_S)
        return r.status_code == 200
    except httpx.HTTPError:
        return False


def load_state(path: Path) -> dict:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def message(kind: str, parts: list[str], since: float, now: float) -> str:
    when = time.strftime("%H:%M", time.localtime(since))
    names = "、".join(parts)
    if kind == "down":
        return (f"Kit 在 Mac mini 上没有响应({names}),从 {when} 起。\n"
                f"Kit is not responding on the Mac mini ({', '.join(parts)}) since {when}.")
    minutes = max(1, round((now - since) / 60))
    return f"Kit 恢复了(停了约 {minutes} 分钟)。\nKit is back (down for about {minutes} min)."


def run_once(now: float | None = None, probe=probe, send=call_parent.telegram_send, settings: dict | None = None,
             state_path: Path | None = None, dry_run: bool = False) -> str:
    """One check. Returns what happened: "up", "down", "alerted", "recovered", "off"."""
    now = now or time.time()
    state_path = state_path or config.DATA_DIR / "watchdog.json"
    opts = call_parent.options(settings)
    if opts.get("downtime_alert") is False:
        return "off"
    down = [name for name, url in CHECKS.items() if not probe(url)]
    state = load_state(state_path)
    result = "up"
    if down:
        state["fails"] = int(state.get("fails", 0)) + 1
        state.setdefault("since", now)
        result = "down"
        if state["fails"] >= DOWN_CHECKS and not state.get("alerted"):
            text = message("down", down, state["since"], now)
            chats = call_parent.chats_for(opts, "both")
            sent = [c for c in chats if dry_run or send(opts, c, text)]
            if dry_run:
                print(text)
            state["alerted"] = bool(sent)
            result = "alerted" if sent else "down"
    else:
        if state.get("alerted"):
            text = message("up", [], state.get("since", now), now)
            if dry_run:
                print(text)
            else:
                for c in call_parent.chats_for(opts, "both"):
                    send(opts, c, text)
            result = "recovered"
        state = {}
    if not dry_run:
        state_path.write_text(json.dumps(state), encoding="utf-8")
    return result


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description="Tell the parents on Telegram when Kit stops answering")
    ap.add_argument("--dry-run", action="store_true", help="print the message instead of sending it")
    args = ap.parse_args(argv)
    result = run_once(dry_run=args.dry_run)
    print(time.strftime("%Y-%m-%d %H:%M:%S"), result)


if __name__ == "__main__":
    main()
