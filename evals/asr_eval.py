"""Speech recognition on the child's own recordings. The recordings and transcripts stay on the Mac.

Put the clips in ~/pet-evals/audio (wav, m4a, mp3...). Next to each clip, a .txt file with the same name holds what she
actually said, typed by the parent ("moon.m4a" and "moon.txt"). Then:

    uv run python evals/asr_eval.py                    # prints totals only
    uv run python evals/asr_eval.py --runs 2           # each clip twice: first (cold) and repeat

Per-clip results (her words and what was heard) are written to ~/pet-evals/results/, never to the repository. What is
printed contains no words, so it can go into evals/results/.

Scored:
  exact     the recognized text equals the transcript after removing spaces and punctuation, ignoring case
  CER       character error rate (Chinese characters and Latin letters each count as one), lower is better
  language  the detected language matches the transcript's main language (mixed clips are counted under "mixed")
  time      recognition time per clip; first run (cold) and repeats reported separately
"""

import argparse
import json
import re
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

AUDIO = Path.home() / "pet-evals" / "audio"
OUT = Path.home() / "pet-evals" / "results"
EXTS = {".wav", ".m4a", ".mp3", ".aac", ".caf", ".flac", ".aiff"}
RATE = 16000


def load(path: Path) -> np.ndarray:
    import soundfile as sf

    try:
        data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    except Exception:  # noqa: BLE001  m4a and other formats libsndfile cannot read: convert with macOS afconvert
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "clip.wav"
            subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(path), str(wav)], check=True, capture_output=True)
            data, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    if sr != RATE:
        mono = np.interp(np.arange(0, len(mono), sr / RATE), np.arange(len(mono)), mono).astype(np.float32)
    return mono


def norm(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.lower())


def units(text: str) -> list[str]:
    return re.findall(r"[一-鿿]|[a-z0-9]", text.lower())


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def main_lang(text: str) -> str:
    zh = len(re.findall(r"[一-鿿]", text))
    en = len(re.findall(r"[A-Za-z]+", text))
    if zh and en:
        return "mixed"
    return "zh" if zh else "en"


def stats(xs: list[float]) -> str:
    if not xs:
        return "-"
    xs = sorted(xs)
    p90 = xs[min(len(xs) - 1, round(0.9 * (len(xs) - 1)))]
    return f"median {statistics.median(xs):.2f} s, p90 {p90:.2f} s, max {xs[-1]:.2f} s (n={len(xs)})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", type=Path, default=AUDIO)
    ap.add_argument("--runs", type=int, default=1)
    args = ap.parse_args()

    clips = sorted(p for p in args.audio.iterdir() if p.suffix.lower() in EXTS) if args.audio.exists() else []
    pairs = [(p, p.with_suffix(".txt")) for p in clips]
    missing = [p.name for p, t in pairs if not t.exists()]
    pairs = [(p, t) for p, t in pairs if t.exists()]
    if not pairs:
        raise SystemExit(f"No clips with transcripts in {args.audio} (clip + .txt of the same name)")
    if missing:
        print(f"{len(missing)} clips have no .txt transcript and are skipped")

    from curiosity_pet.asr import ASR

    asr = ASR()
    asr.transcribe(np.zeros(RATE, dtype=np.float32))  # warm-up, as the server does at start
    rows = []
    for run in range(args.runs):
        for clip, txt in pairs:
            truth = txt.read_text(encoding="utf-8").strip()
            audio = load(clip)
            t = time.perf_counter()
            heard, lang = asr.transcribe(audio)
            dt = time.perf_counter() - t
            ref = units(truth)
            rows.append({"run": run, "clip": clip.name, "truth": truth, "heard": heard, "lang": lang,
                         "want_lang": main_lang(truth), "exact": norm(heard) == norm(truth),
                         "errors": edit_distance(ref, units(heard)), "chars": len(ref),
                         "seconds": len(audio) / RATE, "asr_s": dt})

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"asr-{time.strftime('%Y-%m-%d-%H%M')}.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    first = [r for r in rows if r["run"] == 0]
    print(f"Clips: {len(first)} ({', '.join(f'{k} {sum(r['want_lang'] == k for r in first)}' for k in ('zh', 'en', 'mixed'))})")
    print("| Language | Clips | Exact | CER | Language detected right |\n|---|---|---|---|---|")
    for k in ("zh", "en", "mixed", "all"):
        sel = [r for r in first if k == "all" or r["want_lang"] == k]
        if not sel:
            continue
        cer = sum(r["errors"] for r in sel) / max(1, sum(r["chars"] for r in sel))
        lang_ok = sum(r["lang"] == r["want_lang"] for r in sel if r["want_lang"] != "mixed")
        lang_n = sum(r["want_lang"] != "mixed" for r in sel)
        print(f"| {k} | {len(sel)} | {sum(r['exact'] for r in sel)}/{len(sel)} | {cer:.1%} | "
              f"{f'{lang_ok}/{lang_n}' if lang_n else '-'} |")
    print(f"Recognition time, first run: {stats([r['asr_s'] for r in first])}")
    if args.runs > 1:
        print(f"Recognition time, repeats:   {stats([r['asr_s'] for r in rows if r['run'] > 0])}")
    print(f"Clip length: {stats([r['seconds'] for r in first])}")
    print(f"Per-clip results (her words, local only): {out}")


if __name__ == "__main__":
    main()
