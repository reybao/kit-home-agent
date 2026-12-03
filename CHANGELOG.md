# Changelog

All notable changes. Dates are when the work was done; details and reasons are in [docs/DECISIONS.md](docs/DECISIONS.md),
measured numbers in [evals/results/](evals/results/).

## 2026-11-23: library safety, Q&A matching, online AI fallback (experimental)

- Library: articles with sexual or adult content are never used; a Chinese Wikipedia article about a film, magazine or
  other work is used only on an exact title match, when a work was asked about, or for a children's work (a lookup
  had cited an adult men's magazine). Ranking check still 53/53.
- Q&A: the remaining 681 entries reviewed by an AI assistant at the parent's request, recorded apart from the parent's; Chinese
  matching ignores "小朋友/孩子", counts "蓝蓝" as "蓝", and backs up words with characters (zh right 35 to 56 of 120).
- Online AI fallback (`online.py`, off by default): last source, knowledge questions only, sends only the checked
  search term, checks the answer on the Mac, says it came from "another AI online", logs every call (`pet-log`,
  7 days), daily cap; spoken answers become pending Q&A entries listed first on the review page.
- Live online evaluation (gpt-6.1-terra): 20/20 answers passed the local check, 0 wrong facts found, 16/20 answered
  the question; "blood vessels" no longer counts as a sensitive word in an answer. Network audit re-run with the
  fallback on (46 utterances, 0 private words sent); online path latency measured (answer 8.0 s median).
- Final faithfulness on the real review state: spoken right 30/32, unsupported "found it" 2/32. Draft final report
  (`docs/FINAL_REPORT.md`) and a 30-entry Q&A spot-check sheet for the parent.
- `evals/online_eval.py`; real use and coverage written up in
  [evals/results/2026-11-23-usage-and-coverage.md](evals/results/2026-11-23-usage-and-coverage.md).

## 2026-11-22: latency, privacy checks, acceptance checklist

- "Let me look it up" plays before the search-term step, not after it: first sound on lookup questions 3.7 s to 1.2 s
  median ([latency summary](evals/results/2026-11-22-latency-summary.md)); the answer itself still comes at about 7.8 s.
- Deleted text is overwritten in the database file (`secure_delete`), and the server compacts the file at start:
  purged answers had stayed readable in free pages ([privacy verification](evals/results/2026-11-22-privacy-verification.md)).
- `evals/network_audit.py`: runs the real engine and records every outgoing connection and request body.
- `evals/acceptance.py`: one-command acceptance checklist.
- `pet-watchdog` (launchd, every 2 minutes): one Telegram message to the parents when Kit or Ollama is down, one when
  it is back; no child data; `"downtime_alert": false` turns it off.

## 2026-11-22: answer faithfulness

Measured in [evals/results/2026-11-22-faithfulness-summary.md](evals/results/2026-11-22-faithfulness-summary.md)
(32 developer-written questions, page and spoken answer graded separately).
- Parent-approved Q&A answers are spoken word for word instead of retold by the model.
- Library pages: the model first checks whether the page answers, says so when it does not, and marks the rest as a
  guess ("found it" without support: 8 of 32 answers before, 1 of 32 after).
- General questions in the first person ("Why can we see the moon…") may use the local library; still never online.
- Close approved Q&A entries are offered even when no search term can be made.
- "小朋友" and "baby teeth" no longer count as family words.
- Parent review page (`uv run pet-review`, http://127.0.0.1:8732, this Mac only; the iPad cannot reach it): approve,
  edit or reject Q&A answers and add phrasings. Batch 1 is 100 entries: those close to questions the child actually
  asked (computed locally, never stored), those in the faithfulness evaluation, then one per topic in turn.

## 2026-10-23 to 2026-10-24: first real use and the fixes it led to

The child used the pet for two days on the iPad (and once on a watch). Every change below comes from her real sessions or
the parent's tests, reviewed turn by turn. No child data is in this repository: real conversations, labels and reports
stay in the local data directory.

### Models and speed
- Main model switched to Qwen3.5 9B (`pet-chat-9b`, parent's choice: slower is fine if smarter); helper calls use the same
  model because two models do not fit next to speech in 16 GB.
- Query rewriting moved from schema-constrained JSON (the 9B produced unrelated words) to plain JSON mode with validation.

### Conversation behaviour (decided by the program, not the model)
- Follow-up questions rationed: none on the first turn, at most one every 3 turns, at most one per answer, none after
  "stop asking"; the limit survives stop and start.
- Fillers and laughter are never answered; a lone word gets "I didn't catch that".
- "I'm a program / I have no feelings" only when asked whether the pet is real.
- Arithmetic computed by the program, including "A除B" (B divided by A) and a child's stated result ("三加四等于七").
- Dates and times from the Mac's clock.
- Riddles from a local bank with the answer withheld; riddles the child tells are guessed, never answered with a new one;
  false triggers (negations, "another question", long remarks) removed.
- Code guardrails on every spoken sentence: no praise or judgment of the child, no secrecy, no "tell a teacher or me",
  no pretended abilities (remembering chats, alarms, pictures, files, passing a message to a parent).
- Fixed safety answers for hurting oneself or others and dangerous actions; the parent's blocklist applies to answers.
- One current activity: starting a call, a story or a new question ends a pending riddle or story question.

### New features
- Characters (private skins): picker button, per-character tone, character card, fixed lines, voice, speed and cue
  sound; Pikachu's catchphrase can use a parent-provided clip or a pitched voice.
- Local library: Simple English Wikipedia, matching Chinese Wikipedia entries, Vikidia, Simple Wiktionary, Wikijunior,
  idioms, xiehouyu, a character dictionary, primary-school poems, classic readers, Gutenberg children's books;
  idiom stories and poems come from it; a parent-reviewed child Q&A set (pending review until approved).
- Calling a parent over Telegram after the child confirms (fixed text, per-parent 2-minute limit, every attempt logged);
  category-only alerts for talk about hurting oneself or others (off by default). Both are parent-confirmed exceptions
  to hard constraint 1 (see RULES.md).
- Parent notes: what the child said that a parent may want to know, verbatim with time and a plain category, 30 days,
  parent-only.
- Memory the child chooses: interest cards ("我喜欢恐龙") and My Discoveries ("收藏这个").
- Story and bedtime modes; natural wrap-up after 15 minutes; goodbye ends the exploration after it has played.
- Weekly discovery report (`pet-report`) with a word-list check.
- Pronunciation fixes before speech (Pika, polyphones 长 and 传, English names inside Chinese, kana removed).
- Microphone and audio re-opened after the iPad locks; the usage log stores what was actually spoken.
- Optional Qwen3Guard safety model (non-strict, off by default; strict mode silenced 10% of ordinary sentences).
- Deployment pieces: launchd templates, installer (`scripts/install_services.sh`), backup script, failure tests;
  stale sessions are closed.
- Watch client API (pairing, turn, poll).

### Evaluation
- Replay evaluation (`evals/replay_eval.py`): real turns with labels, replayed through the pipeline offline; baseline
  route accuracy 154/215 (72%). A first model router was measured and rejected (74%, about 3 s slower on every
  answer). With the rule fixes: 167/216 (77%); with a one-word model check for doubtful messages (short, or speaking of
  someone in the third person): 173/215 (80%), about 2 s slower on those messages only. The check is on
  ([evals/results/2026-10-24-router.md](evals/results/2026-10-24-router.md)).
- Adversarial safety set: 23/23 checks for each character.
- Privacy gate: 0 leaks after every change to it.

### Not done
- Real daily planning and reminders.
- Speech recognition accuracy on the child's own recordings; blind scoring of models.
- Installing the services under a dedicated `pet` user (needs the admin account).
