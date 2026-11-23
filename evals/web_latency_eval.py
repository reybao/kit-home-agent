"""Stage 2: speak latency through the web service (WebSocket).

Simulates an iPad: sends synthesized fictional questions to the service at real-time speed (512 samples every 32 ms), padded with silence at the end,
and records the time from "last speech sample sent" to "first sentence audio received", including the server-side VAD wait.
Excludes the Wi-Fi and Tailscale transport between the iPad and the Mac (typically a few to tens of milliseconds on a LAN).

Start the server first: uv run pet-server
Usage:    uv run python evals/web_latency_eval.py [--url ws://127.0.0.1:8730/ws] [--runs 3] [--label idle] [--json out.json]

Point it at a separate test instance, not the child's service, so the test questions are not recorded as her usage:
    PET_DATA_DIR=<test dir> PET_SERVER_PORT=8740 PET_WATCH_PORT=8741 uv run pet-server
(the test dir links the real library and copies settings.json with call_parent switched off).

Reported separately (median, p90, max):
  first turn   the first question after the service started (model just loaded)
  cold         the first time each question is asked
  repeat       the same question asked again (the model can reuse more of its work)
"""

import argparse
import asyncio
import json
import statistics
import time

import numpy as np
import websockets

QUESTIONS = [
    ("zh", "为什么月亮白天也会出现?"),
    ("zh", "蚂蚁为什么排队走路?"),
    ("zh", "彩虹是怎么来的?"),
    ("en", "Why is the sky blue?"),
    ("en", "How do fish breathe under water?"),
    ("en", "Where does rain come from?"),
    ("zh", "恐龙为什么会 extinct 呢?"),
    ("en", "Why do 熊猫 eat bamboo all day?"),
]
# Questions that nothing local answers, so they reach the online AI fallback when it is switched on
ONLINE_QUESTIONS = [
    ("zh", "金毛犬为什么会掉毛?"),
    ("en", "Why do fingers get wrinkly in the bath?"),
]
CHUNK = 512
SR = 16000
BUDGET_S = 3.0


def synthesize_questions(questions=QUESTIONS):
    from curiosity_pet.tts import TTS, trim_silence

    tts = TTS()
    out = []
    for lang, q in questions:
        a = trim_silence(tts.synthesize(q, lang))
        a16 = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / 24000)), np.arange(len(a)), a)
        out.append((q, (np.clip(a16, -1, 1) * 32767).astype("<i2")))
    return out


async def one_turn(ws, pcm):
    """Send and receive in parallel: sending runs at real-time speed and stops as soon as the server decides the utterance is over (state=thinking)."""
    stream = np.concatenate([pcm, np.zeros(int(1.5 * SR), dtype="<i2")])
    t = {"speech_end": None, "first_audio": None, "first_answer": None}
    pending = {"filler": False}
    thinking = asyncio.Event()
    heard = {"text": ""}

    async def sender():
        t0 = time.perf_counter()
        for i in range(0, len(stream), CHUNK):
            if thinking.is_set():
                return
            await asyncio.sleep(max(0, t0 + i / SR - time.perf_counter()))
            await ws.send(stream[i : i + CHUNK].tobytes())
            if t["speech_end"] is None and i + CHUNK >= len(pcm):
                t["speech_end"] = time.perf_counter()

    async def receiver():
        while True:
            m = await ws.recv()
            if isinstance(m, bytes):
                now = time.perf_counter()
                t["first_audio"] = t["first_audio"] or now
                if not pending["filler"]:
                    t["first_answer"] = t["first_answer"] or now
                continue
            msg = json.loads(m)
            if msg.get("type") == "sentence":
                pending["filler"] = is_filler(msg["text"])
            if msg == {"type": "state", "state": "thinking"}:
                thinking.set()
            elif msg["type"] == "heard":
                heard["text"] = msg["text"]
            elif msg["type"] == "done":
                return

    await asyncio.gather(sender(), receiver())
    await ws.send(json.dumps({"type": "playback_done"}))
    while json.loads(await ws.recv()) != {"type": "state", "state": "listening"}:
        pass
    latency = t["first_audio"] - t["speech_end"] if t["first_audio"] else None
    answer = t["first_answer"] - t["speech_end"] if t["first_answer"] else None
    return heard["text"], latency, answer


def is_filler(text):
    """"Let me look it up" and "I'm not sure, this is my guess": said before the answer itself."""
    from curiosity_pet.lookup import FILLER
    from curiosity_pet.prompts import GUESS_SPOKEN

    return text.strip() in {*FILLER.values(), *GUESS_SPOKEN.values()}


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def summary(label, xs):
    if not xs:
        return f"| {label} | 0 | - | - | - | - |"
    return (f"| {label} | {len(xs)} | {statistics.median(xs):.2f} | {pct(xs, 90):.2f} | {max(xs):.2f} | "
            f"{sum(x <= BUDGET_S for x in xs)}/{len(xs)} |")


async def main_async(url, runs, label, out, questions=QUESTIONS):
    clips = synthesize_questions(questions)
    rows = []
    origin = "http://" + url.split("//", 1)[1].split("/", 1)[0]
    async with websockets.connect(url, origin=origin, max_size=None) as ws:
        assert json.loads(await ws.recv())["state"] == "listening"
        for run in range(runs):
            for i, (q, pcm) in enumerate(clips):
                heard, latency, answer = await one_turn(ws, pcm)
                kind = "first" if run == 0 and i == 0 else ("cold" if run == 0 else "repeat")
                rows.append({"run": run, "kind": kind, "q": q, "heard": heard, "latency_s": latency, "answer_s": answer})
                nan = float("nan")
                print(f"{kind:6} first sound {latency or nan:5.2f}s  answer {answer or nan:5.2f}s  {q}  ->  {heard}", flush=True)
    for key, what in (("latency_s", "first sound (may be \"let me look it up\")"), ("answer_s", "first sentence of the answer itself")):
        lat = lambda k: [r[key] for r in rows if r["kind"] in k and r[key] is not None]  # noqa: E731
        print(f"\n{label}: end of speech to {what} (s)\n")
        print("| Turns | n | Median | p90 | Max | Within 3 s |\n|---|---|---|---|---|---|")
        for name, kinds in (("first turn", ("first",)), ("cold", ("first", "cold")), ("repeat", ("repeat",)),
                            ("all", ("first", "cold", "repeat"))):
            print(summary(name, lat(kinds)))
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"label": label, "rows": rows}, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8730/ws")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--label", default="")
    ap.add_argument("--json")
    ap.add_argument("--online", action="store_true", help="ask ONLINE_QUESTIONS (the online AI path) instead")
    a = ap.parse_args()
    asyncio.run(main_async(a.url, a.runs, a.label, a.json, ONLINE_QUESTIONS if a.online else QUESTIONS))


if __name__ == "__main__":
    main()
