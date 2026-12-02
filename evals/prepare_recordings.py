"""Make the child's recordings for asr_eval.py quick to collect. Everything stays on the Mac, outside the repository.

The questions below are fictional and written by the developer; she reads them aloud. That measures recognition of
her voice on read speech, which is easier than free speech, so say so when reporting.

1. Print the reading sheet (30 short questions: 15 Chinese, 10 English, 5 mixed):

       uv run python evals/prepare_recordings.py --sheet

2. Record ONE voice memo on a phone or iPad: she reads the questions in order, with a pause of about two seconds
   between them and nobody else talking. Send the file to the Mac (AirDrop).

3. Split it into clips, with the transcripts written for you:

       uv run python evals/prepare_recordings.py --split ~/Downloads/memo.m4a

   It cuts at the pauses and must find exactly 30 clips; otherwise it writes nothing and says how many it found
   (use --from N --to M to record or split a part again, or --pause to change the pause length).

4. If she said something different from the sheet for a clip, correct that clip's .txt in ~/pet-evals/audio.
   Then: uv run python evals/asr_eval.py --runs 2
"""

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

from asr_eval import AUDIO, RATE, load

PROMPTS = [
    "为什么天空是蓝色的?", "小鸟为什么会飞?", "鱼在水里怎么呼吸?", "彩虹有几种颜色?", "为什么冬天会下雪?",
    "月亮为什么会变形状?", "恐龙为什么不见了?", "蚂蚁为什么排队走路?", "树叶为什么会变黄?", "为什么海水是咸的?",
    "大熊猫喜欢吃什么?", "星星为什么会一闪一闪的?", "打雷是怎么回事?", "长颈鹿的脖子为什么那么长?", "我想听一个谜语。",
    "Why is the sky blue?", "How do fish breathe under water?", "Where does rain come from?", "Why do cats purr?",
    "How many legs does a spider have?", "Why do leaves fall in autumn?", "What do pandas eat?", "Why is the sea salty?",
    "How do birds fly?", "Can you tell me a riddle?",
    "恐龙为什么会 extinct 呢?", "Why do 熊猫 eat bamboo?", "彩虹用英语怎么说?", "什么是 volcano?", "我想知道 butterfly 是怎么变出来的。",
]
FRAME = RATE // 50  # 20 ms


def segments(audio: np.ndarray, pause_s: float) -> list[tuple[int, int]]:
    """Stretches of speech separated by at least pause_s of quiet. The level is relative to this recording."""
    n = len(audio) // FRAME
    rms = np.sqrt((audio[: n * FRAME].reshape(n, FRAME) ** 2).mean(axis=1))
    loud = rms > max(np.percentile(rms, 20) * 3, np.percentile(rms, 95) * 0.08)
    gap, out, start, last = int(pause_s * 50), [], None, None
    for i, on in enumerate(loud):
        if on:
            start = i if start is None else start
            last = i
        elif start is not None and i - last >= gap:
            out.append((start, last))
            start = None
    if start is not None:
        out.append((start, last))
    pad = 10  # 0.2 s kept on each side
    return [(max(0, a - pad) * FRAME, min(n, b + pad + 1) * FRAME) for a, b in out if b - a >= 15]  # drop sounds under 0.3 s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--split", type=Path)
    ap.add_argument("--from", dest="first", type=int, default=1)
    ap.add_argument("--to", dest="last", type=int, default=len(PROMPTS))
    ap.add_argument("--pause", type=float, default=1.2)
    a = ap.parse_args()
    wanted = PROMPTS[a.first - 1 : a.last]
    if a.sheet or not a.split:
        for i, p in enumerate(wanted, a.first):
            print(f"{i:2}. {p}")
        return
    found = segments(load(a.split.expanduser()), a.pause)
    if len(found) != len(wanted):
        lens = ", ".join(f"{(e - s) / RATE:.1f}" for s, e in found)
        raise SystemExit(f"Found {len(found)} clips, expected {len(wanted)}. Nothing written. Clip lengths (s): {lens}")
    AUDIO.mkdir(parents=True, exist_ok=True)
    audio = load(a.split.expanduser())
    for i, ((s, e), text) in enumerate(zip(found, wanted), a.first):
        sf.write(str(AUDIO / f"read-{i:02}.wav"), audio[s:e], RATE)
        (AUDIO / f"read-{i:02}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {len(found)} clips and transcripts to {AUDIO}")


if __name__ == "__main__":
    main()
