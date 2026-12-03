# Kit: final report (draft, 2026-11-23)

Kit is a local, privacy-first voice learning companion for one 7.5-year-old child, in Chinese and English. It runs
on a Mac mini M4 (16 GB): speech recognition, the 9B language model, speech synthesis and all storage stay on the
Mac. The iPad reaches it only through the family's private tailnet. This report answers the midpoint feedback point
by point. Every number carries a label:

- **measured**: run on the real system;
- **simulated**: a stand-in for one part (synthesized voice, simulated clock, a stand-in online model);
- **to do**: not done yet, with the reason.

Full results are in [evals/results/](../evals/results/), design reasons in [DECISIONS.md](DECISIONS.md), and
changes in [CHANGELOG.md](../CHANGELOG.md).

## 1. What it was actually used for at home

Counts only, from 4 days of real use at home, 2026-10-24 to 2026-11-18,
by the child and the parent together; the log does not record who asked each question
([usage and coverage](../evals/results/2026-11-23-usage-and-coverage.md)). **Measured.**

- 326 questions in 76 sessions; 43 were looked up.
- Half of the turns are chat and play (157). After that: asking for a parent (27), cartoons and stories (24), riddles
  (20), people (19), arithmetic (15), and science-type topics, about 40 in total.
- Of 133 knowledge-like questions, only **9** were close to any of the 713 prepared Q&A entries.

This changed the plan. A prepared, reviewed answer set cannot be the main way to cover real questions. Kit now:

1. answers from local, reviewed material first;
2. then from the local library and Wikipedia;
3. then, as an experiment, from an online model (section 5), whose answers become review candidates, so the
   reviewed set grows from real questions.

## 2. Faithfulness: is what Kit says supported by what it found?

Feedback: score retrieval and the spoken answer separately, starting with the moon example.

- **Method.** 32 developer-written questions (16 Chinese, 16 English), each graded by hand on three things: page
  right, material holds the answer, spoken answer right. Plus a fourth: "found it" said without support.
- **Changes.** Approved Q&A is spoken word for word. A library page is first checked for whether it answers; if it
  does not, Kit says so and marks the rest as a guess. Chinese Q&A matching was improved.

| Run | Page right | Material holds answer | Spoken right | Unsupported "found it" |
|---|---|---|---|---|
| Midpoint pet (before the changes) | 26/32 | 16/32 | 23/32 | 8/32 |
| **Final system**, real review state | **32/32** | **31/32** | **30/32** | **2/32** |

All numbers are **measured** and graded by hand by the developer
([final summary](../evals/results/2026-11-23-faithfulness-final-summary.md);
[earlier runs](../evals/results/2026-11-22-faithfulness-summary.md)).

- The moon question is now answered from an approved entry, word for word.
- Both remaining errors come from the model retelling a library page: it said Pikachu is a "big mouse", and it gave
  a Great Wall length that is not in the page. Both times it still said "I found it".
- Approved Q&A had no errors.

## 3. Time and recognition in real conditions

Feedback: measure time and recognition in real conditions, cold and repeat, median and tail.

- Through the WebSocket, as the iPad connects, with synthesized speech streamed in real time (measured voice path,
  **simulated** voice) ([latency summary](../evals/results/2026-11-22-latency-summary.md)):
  - lookup questions: first sound ("let me look it up") **1.2 s** median, 1.3 s max, 24/24 within 3 s;
  - the answer itself **7.8 s** median, 8.9 s p90.
- Speech recognition 0.13 s median, speech synthesis 0.18 s median per sentence (**measured**).

- On the online AI path (2 questions × 3, **measured**, simulated voice): first sound 1.25 s median; the answer 8.0 s
  median, 10.2 s max. That is about the same as a library lookup.

- **To do:** recognition on her own voice (30 to 50 recordings, `evals/asr_eval.py`). Synthesized adult speech is
  easier to recognize than a child's, so the current numbers are a lower bound on errors.

## 4. Content set reviewed before she hears it

Feedback: a parent-reviewed content set.

- 713 Q&A entries are approved. The parent approved 32 in person. At the parent's request Claude reviewed the other
  681; these are recorded as `"by": "claude"` and reported separately.
- **Parent spot check (measured, 2026-11-29).** The parent read 30 entries drawn at random from the 681
  Claude-reviewed ones and found 30/30 OK; no answer was changed
  ([sheet](../evals/results/2026-11-23-qa-spotcheck.md)). So the parent has read 62 of the 713 in person.
- Riddles come from a fixed local bank (160 per language). The program checks the answer, never the model.
- **Library safety (measured).** A real lookup had cited an adult men's magazine. Articles with sexual or adult
  content are now never used: about 950 Wikipedia articles plus a few dictionary and idiom entries. Chinese Wikipedia
  articles about works not made for children are used only on an exact match: 6,732 articles. The ranking check
  stays 53/53, and her cartoons are found as before.

## 5. Online AI fallback (experimental)

The parent asked whether an online model could answer what the local material cannot, with the local model as the
filter. Built and switched on by the parent (`gpt-6.1-terra`), capped at 20 calls a day
([evaluation](../evals/results/2026-11-23-online-eval.md)).

- **Order.** The online model is used last, and only for knowledge questions.
- **What it is sent.** One line: the question itself when it passes the gatekeeper `privacy.check_question`
  (added 2026-12-02, see the end of this section), otherwise the same privacy-checked search term Wikipedia gets.
  Never her voice, history, names or places. Sensitive questions stop before any lookup.
- **Checks before speaking.** Every answer is checked on the Mac: rules first, then the local 9B's "suitable for a
  7-year-old" judgment.
- **How it is spoken.** A passing answer is spoken word for word after "我问了网上的另一个 AI，它说：". A failing
  one is never spoken; Kit says "ask your mom or dad" instead.
- **Logging.** Every call is logged locally for 7 days (`pet-log`). Each spoken answer becomes a pending Q&A entry.

Results:

| | Result | Label |
|---|---|---|
| Private words in a term sent online (24 questions with names, school, family) | 0 / 24 | measured |
| Ordinary answers spoken / unsuitable answers declined by the local check | 8 / 8, 10 / 10 | measured, fixed answers |
| Real online answers passing the check, wrong facts found, answering the question | 20 / 20, 0, 16 / 20 | measured, graded by the developer |
| Time per online call | 3.0 s median, 4.8 s max | measured |

**Fix (2026-12-02, parent decision).** The 4 misses came from search terms that had lost the point of the question:
"金毛犬 掉毛" does not say she asked why. The question is now sent instead of the term, but only through a rule-based
gatekeeper (`privacy.check_question`): it must pass every rule the term passes (no first person, family, listed names,
school, address, numbers, feelings, secrets, sensitive topics, blocked words, time or place of her day) and may add
nothing to the checked term except question words. A question that fails stays on the Mac and the term is sent as
before. Re-measured the same day: private words sent online 0 / 24 (two questions reached the online AI, both as whole
questions); the network audit again found 0 / 46 utterances with a private word in any outgoing request, and of its
4 online AI requests "金毛犬为什么会掉毛?" went out whole while "小美家的金毛犬豆豆为什么会掉毛?" went out as "金毛犬 掉毛".
26 new tests, 790 in all. The table above is from the term-only version; the 16 / 20 was not re-graded.

## 6. Network, access and deletion

Feedback: verify network, access and deletion behaviour.

| Check | Result | Label |
|---|---|---|
| Hosts Kit contacts (46 utterances with names, school, family, moods, secrets, sensitive topics; online AI on) | Wikipedia, OpenAI (online AI), Telegram (parent messages); nothing else | measured |
| Private words in any outgoing request | 0 / 46 | measured |
| What OpenAI receives | the fixed instruction plus the checked search term (`金毛犬 掉毛`; since 2026-12-02 the gated question instead, see the online AI section); "小美", "豆豆", "Lily" stayed local | measured |
| Telegram messages | category, time and device only ("Your daughter talked about being bullied, 01:11 · iPad") | measured, sending blocked |
| Ports | all on 127.0.0.1; refused from the home network and the tailnet IP; Tailscale serves only Kit, Funnel off | measured |
| DNS rebinding and cross-site requests | foreign Host 400, foreign Origin 403 | measured |
| Deleted text (7-day answers and search terms, 30-day parent notes) | gone from the rows and from the database file (`secure_delete` plus `VACUUM`) | simulated clock, real file |
| A phone outside the tailnet | to do (needs the parent's phone) | to do |

Details: [privacy verification](../evals/results/2026-11-22-privacy-verification.md), section 5 for the re-run with
the online AI on.

## 7. Repeatable acceptance

`uv run python evals/acceptance.py` checks, in one command:

- the tests pass;
- the service runs;
- every port listens on loopback only;
- Kit cannot be reached on the home network or the tailnet IP directly;
- Tailscale serves only Kit, tailnet-only, with Funnel off;
- foreign Host and Origin headers are refused;
- deleted text is gone from the database file;
- there are no secrets in the repository;
- the models are present.

`--full` adds the privacy gate with the model. The last run passed 9/9. A downtime watchdog tells the parents on
Telegram once when Kit or Ollama is down and once when it is back (tested for real on 2026-11-22).

Checks that need a person are in [FINAL_HANDS_ON.md](FINAL_HANDS_ON.md):

- a phone outside the tailnet;
- Telegram messages arriving;
- reboot recovery;
- her recordings;
- a supervised trial.

## 8. Limits

- The developer wrote the evaluation questions and graded the answers. The parent has not yet graded them.
- Recognition has not been measured on her own voice yet.
- The online fallback has been evaluated on developer-written questions, not yet on her real use.
- A whole-machine packet capture needs sudo, so it was not done. The network audit covers Kit's own process.
- 4 days of real use is a small sample, and it mixes the child's questions with the parent's: the log cannot
  tell them apart, so none of the usage counts is the child's alone.
