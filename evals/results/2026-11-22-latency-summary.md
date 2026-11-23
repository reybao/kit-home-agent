# Latency in real conditions, 2026-11-22

Teacher feedback: measure time and recognition in real conditions, cold and repeat, median and tail, and mark what is
measured, simulated, or a later fix.

## Method

- `evals/web_latency_eval.py --runs 3`: 8 questions (Chinese, English, mixed; all are "why/what" questions that trigger a
  lookup), each asked 3 times through the WebSocket, as the iPad does. Audio is synthesized by Kokoro and streamed at
  real time (512 samples every 32 ms), then silence. The time runs from the last speech sample to the first audio the
  service sends back, so it **includes the 0.8 s end-of-speech wait** (VAD) and speech recognition.
- Run against a separate test instance (port 8740, scratch data directory linked to the real library, calling a parent
  off), so test questions are not logged as the child's usage.
- Two loads: the child's service running at the same time (both hold models in memory), and the test instance alone.
- "First sound" and "answer" are reported separately. The first sound may be "let me look it up"; the answer is the first
  sentence of the answer itself.
- Raw rows: `2026-11-22-latency-{loaded,idle,idle-early}-raw.json`.

Not covered: Wi-Fi and Tailscale between the iPad and the Mac (a few to tens of ms on the home network), and her own
voice (see "Recognition" below).

## Results: first sound

| Condition | Label | First turn after start | Cold (n=7) median / p90 | Repeat (n=16) median / p90 | All 24: max, within 3 s |
|---|---|---|---|---|---|
| Child's service also running | measured, simulated voice | 8.41 s | 3.86 / 4.16 s | 3.76 / 4.24 s | 8.41 s, 0/24 |
| Test instance alone | measured, simulated voice | 4.50 s | 3.89 / 3.98 s | 3.65 / 4.52 s | 4.61 s, 0/24 |
| Alone, "let me look it up" said before the search-term step (shipped today) | measured, simulated voice | 1.25 s | 1.21 / 1.27 s | 1.20 / 1.24 s | 1.31 s, 24/24 |

The first turn after a start is slow when two copies of the models share 16 GB (8.4 s): the model is being paged back in.
On the real Mac only one service runs, so the "alone" rows are the relevant ones.

## Results: the answer itself

| Condition | Label | Cold median / p90 | Repeat median / p90 | All 24: median, p90, max |
|---|---|---|---|---|
| Alone, early "let me look it up" | measured, simulated voice | 7.60 / 8.19 s | 7.94 / 8.85 s | 7.81, 8.85, 9.48 s |

The midpoint figure (median 3.14 s, 2026-11-17) was measured with `latency_eval.py` on questions that need no lookup.
For questions that do need one, which are most of her "why" questions, the answer starts about 7.8 s after she stops
speaking. The early "let me look it up" fills the first 1.2 s, so she hears that the program is working, but the wait
for content is the real gap.

## Where the time goes (in-process, 4 questions; recognition and synthesis 3 runs each)

| Stage | Time |
|---|---|
| End-of-speech wait (VAD) | 0.8 s (fixed) |
| Speech recognition of a short question | 0.13 s median, 0.34 s max (12 runs) |
| Choosing the search term (a call to the 9B model) | 2.4 to 2.9 s |
| Library or Wikipedia lookup | 0.01 s (library) to 0.5 s (online) |
| Model's first token with the reference | 0.9 to 2.5 s |
| First clause ready for speech | 1.2 to 2.7 s |
| Speech synthesis of a first clause | 0.18 s median, 0.20 s max (12 runs) |

The search-term step is the largest single cost.

## Tried, not shipped: picking the library page without the model (later fix)

A search term built from the question's own words in code (no model call) was tried on the 32 questions of the
faithfulness evaluation ([summary](2026-11-22-faithfulness-summary.md)). Same check for both (top page in the expected
list): 25/32 with the code-built term, 25/32 with the model's term, with different misses. The code-built term found
"海" and "Yawn" where the model's term did not, and missed "孙悟空 (七龙珠)" and "Moon" where the model's term found them.
It takes 1 to 23 ms instead of 2.4 to 2.9 s.

Not shipped before the final: the online lookup still needs the model's privacy-checked term, the two approaches miss
different questions, and the change would need the faithfulness and library evaluations run again. Candidate later fix:
try the code-built term on the local library first and call the model only when the library has no confident match.

## Recognition

| Set | Label | Result |
|---|---|---|
| The 24 synthesized questions above | measured, simulated voice | 24/24 correct words; 9 differ only in spacing or punctuation ("underwater", "extinct呢") |
| Her own voice, 30 to 50 clips in `~/pet-evals/audio` | not measured yet | needs recordings from the parent; the clips stay on the Mac and are never committed |

## Summary for the final

- Measured: first sound 1.2 s median, 1.3 s max (24/24 within 3 s) after today's change; answer content 7.8 s median,
  8.9 s p90.
- Simulated: the child's voice (synthesized speech); iPad network not included.
- Later fix: skip the model's search-term step for library-only questions; recognition on her own recordings.

## Online AI path (2026-11-23)

`evals/web_latency_eval.py --online --runs 3`: two questions that nothing local answers ("金毛犬为什么会掉毛?",
"Why do fingers get wrinkly in the bath?"), each asked 3 times through the WebSocket. Separate test instance (port
8740, scratch data directory, parents' settings with the online AI on, calling a parent off), with the child's
service also running. All 6 turns were answered by the online model (`online_log`: used 6). Raw rows:
[2026-11-23-latency-online-raw.json](2026-11-23-latency-online-raw.json). Label: **measured**, synthesized voice.

| End of speech to | n | Median | p90 | Max |
|---|---|---|---|---|
| first sound ("let me look it up") | 6 | 1.25 s | 1.27 s | 1.31 s |
| first sentence of the answer ("我问了网上的另一个 AI，它说：…"), cold | 2 | 9.56 s | 10.17 s | 10.17 s |
| the same, repeat | 4 | 7.76 s | 7.97 s | 7.97 s |

The online path is about as slow as a library lookup retold by the model (7.8 s median): it skips the model's retelling
but adds the Wikipedia attempt and the online call (3.0 s median).
