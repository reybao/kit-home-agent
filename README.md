# Kit

**A private AI agent for kids, run at home.**

Kit is a program kitten on my daughter's iPad. She asks questions by voice in Chinese or English; speech recognition,
the language model, the reviewed offline library, the safety rules and speech synthesis all run on a 16GB Mac mini at
home. The model suggests, rules in code decide. A separate one-tap button reaches a parent.

Internal names (`curiosity_pet`, `pet-server`, `com.curiositypet.*`) keep the project's earlier working title.

- **Architecture and design (technical companion to the October 29 proposal)**: [docs/PROPOSAL.md](docs/PROPOSAL.md)
- **Rules (hard constraints, component stack, stage acceptance)**: [RULES.md](RULES.md)
- **Decision log and reasons for revisions**: [docs/DECISIONS.md](docs/DECISIONS.md)
- **Measured data**: [evals/results/](evals/results/)
- **Changes**: [CHANGELOG.md](CHANGELOG.md)

![Kit on the iPad: the kitten, a Start button and a Get Mom or Dad button](docs/images/kit-ipad.jpg)

## How it works

1. **Hears her.** The iPad page streams the microphone to the Mac; Silero VAD finds the end of her sentence and
   Qwen3-ASR (0.6B, MLX) turns it into text. The audio is not kept.
2. **Rules in code decide.** Safety checks (harm, danger, death, secrecy, bullying) and fixed answers run before any
   model. Then Kit looks for an answer in a fixed order: parent-reviewed Q&A (spoken word for word), the offline
   library (about 535,000 entries), Wikipedia (a privacy-checked topic term only), and, if switched on, an online AI
   (the same checked term only; its answer is checked on the Mac before it is spoken).
3. **The model only talks.** Qwen3.5 9B in Ollama puts the material into child-friendly words; Kokoro speaks it,
   sentence by sentence.
4. **Parents stay in charge.** A one-tap "Get Mom or Dad" button, category-only Telegram alerts, a review page for
   answers (`uv run pet-review`) and a facts-only usage log (`uv run pet-log`), all on the Mac.

Code map: `src/curiosity_pet/pipeline.py` (one turn, start to finish), `safety.py`, `privacy.py`, `lookup.py`,
`library.py`, `qa.py`, `online.py`, `asr.py`, `tts.py`, `server.py` (iPad page and WebSocket), `web/` (the page).

## Status (final, 2026-12-03)

Each number says whether it is measured, simulated, or still to do. Full write-up: [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md).
- In use at home: my daughter and I asked Kit 326 questions in 76 sessions over four days (measured, counts only);
  only 9 of 133 knowledge-like questions were close to a prepared answer, so the answer order above was introduced;
  [usage and coverage](evals/results/2026-11-23-usage-and-coverage.md).
- Answer faithfulness, retrieval and spoken answer graded separately on 32 questions: spoken right 23/32 at the
  midpoint, 30/32 now (unsupported "found it" 8/32 to 2/32);
  [summary](evals/results/2026-11-23-faithfulness-final-summary.md).
- Time, through the WebSocket on lookup questions (measured, synthesized voice): first sound 1.2 s median; the answer
  itself 7.8 s median, 8.9 s p90; [summary](evals/results/2026-11-22-latency-summary.md).
- Privacy (measured; deletion on a simulated clock): only Wikipedia, Telegram and (when switched on) the online AI are
  contacted, with 0 private words in 46 test utterances; Kit is reachable only through the tailnet; deleted text is
  gone from the database file; [summary](evals/results/2026-11-22-privacy-verification.md).
- Reviewed content: 713 approved Q&A entries; 32 approved by the parent, 681 reviewed by an AI assistant at the parent's
  request (recorded separately), 30/30 fine in the parent's random spot check;
  [spot check](evals/results/2026-11-23-qa-spotcheck.md).
- Online AI fallback (experimental, off by default): 0 private words sent in 24 questions, 10/10 unsuitable answers
  declined, 20/20 real answers passed the local check; [evaluation](evals/results/2026-11-23-online-eval.md).
- One command checks the setup: `uv run python evals/acceptance.py` (9 of 9 checks pass, 790 tests).
- Next: recognition measured on her own recordings (`evals/asr_eval.py`, recordings stay on the Mac), faster answers
  for library questions, and more reviewed answers grown from her real questions.
- Buddies: besides the built-in kitten, private characters can be added from the data directory, never from the
  repository ([docs/SKIN.md](docs/SKIN.md)).

## Status (midpoint, 2026-11-18)

Since October 24: a one-tap "Get Mom or Dad" button on the page (no model involved, rate limited, logged); fixed answers
for questions about death and for requests to keep a secret from a parent; English harm-to-others matched like Chinese;
a parent alert when she says she was bullied or hit (category only). After real use the live setup runs the 9B model
(settings.json `chat_model`; the code default is still the 4B). Measurements:
[evals/results/2026-11-17-midpoint.md](evals/results/2026-11-17-midpoint.md). Midpoint video script:
[docs/MIDPOINT_VIDEO.md](docs/MIDPOINT_VIDEO.md).

Still open: median time to first audio is 3.14 s with the 9B model (target under 3 s); the 100 reviewed library entries
(861 written, parent review not finished); accurate retelling of library pages; recognition accuracy on her own voice;
the action rules in one layer; privacy checked by watching network traffic, access and deletion.

| What it does | Measured |
|---|---|
| Tap on the iPad, talk to the kitten, answers play sentence by sentence with highlighted text | Median 3.1 s with the 9B model (2026-11-17); 2.3 s with the 4B model (2026-10-24), end of speech to first audio |
| Answers in the language the child asked in (Chinese, English, mixed) | 36/36 |
| When there is no local material, sends only a topic term stripped of personal information to Wikipedia, and cites the source | 0 leaks in the privacy test of 38 utterances |
| Local library: Simple English and Chinese Wikipedia opening paragraphs, Vikidia, Simple Wiktionary, Wikijunior, Chinese idioms, xiehouyu, a character dictionary, primary-school poems, classic readers, Gutenberg children's books; searched offline before going online (`uv run pet-library build`) | 53/53 ranking check, about 1 ms per search |
| Parent-reviewed answers: approved Q&A answers are spoken word for word; library pages are retold only as far as they answer, otherwise said to be a guess; review page on the Mac only (`uv run pet-review`) | Spoken right 23/32 at the midpoint, 26/32 now, 32/32 with the entries approved (simulated, 2026-11-22, [summary](evals/results/2026-11-22-faithfulness-summary.md)) |
| British Shorthair blue cat look, four states; the small light on the collar marks it as a "program" | |
| Usage log: facts of each exploration and each question (duration, topic, follow-ups, whether a lookup was made); answer text deleted after 7 days | `uv run pet-log` |
| Private skin: replace the artwork, name and catchphrase from the data directory, never from the repo | [docs/SKIN.md](docs/SKIN.md) |
| Program-run conversation rules: rationed follow-up questions, arithmetic computed, riddles from a local bank with the answer withheld, "this is my guess" when no material backs a specific question | `evals/behavior_eval.py` |
| Characters (private skins) with a picker, each with its own tone, voice and cue sound | [docs/SKIN.md](docs/SKIN.md) |
| Safety in code: no praise or judgment of the child, no secrecy, no pretended abilities, fixed answers for harm, danger, death and secrecy | adversarial set 21 or 22 of 23 (2026-11-17, misses read one by one: the checks are too literal); 23/23 on 2026-10-24 |
| Calling a parent over Telegram after the child confirms; category-only alerts for talk about harm (both parent-approved) | `evals/call_parent_eval.py` |
| Memory the child chooses (interest cards, My Discoveries), stories and bedtime stories, natural wrap-up | |
| Weekly discovery report, facts only | `uv run pet-report` |
| Replay evaluation on real (local, never committed) conversations | 154/215 baseline route accuracy |
| Online AI fallback (experimental, off by default): only a question that passed the privacy gate, or else the checked search term, is sent; the answer is checked on the Mac, said with its source, logged and capped; spoken answers become Q&A review candidates | `uv run python evals/online_eval.py` |
| Downtime alert: the parents get one Telegram message when Kit or Ollama stops answering for about 4 minutes, and one when it is back (no child data) | `uv run pet-watchdog --dry-run` |
| One-command acceptance checklist: tests, service, ports, tailnet-only, Host/Origin checks, deletion on disk, repo scan | `uv run python evals/acceptance.py` |
| 790 tests | `uv run pytest` |

Not done yet: daily planning and reminders, speech recognition accuracy on the child's recordings, installing the services under a dedicated user. See [CHANGELOG.md](CHANGELOG.md).

## Privacy

The child's voice, own words, conversation history, memory and mood never leave this machine (what may leave: checked
topic terms to Wikipedia, category-only Telegram messages to the parents, and, only if switched on, the same checked
term to the online AI fallback below). The repository contains no child data, recordings, databases or keys;
parent settings (contact info, family names, blocklist, Telegram bot settings) live in `settings.json` in the local data directory and are not committed. See section 11 of [docs/PROPOSAL.md](docs/PROPOSAL.md).

Online AI fallback (experimental, **off by default**). For a knowledge question that nothing local and no Wikipedia
page answered, Kit can ask an online model (OpenAI). It sends one line. That line is her question only when a rule-based gate in the code passes it: no first person, family,
names the parent listed, school, address, numbers, feelings or secrets, and nothing added to the already-checked
search term except question words ("金毛犬为什么会掉毛?" over "金毛犬 掉毛"). Any other question stays on the Mac and only
the checked search term is sent, as for Wikipedia. Never her voice, history, names or places; sensitive questions stop
before any lookup. The answer is checked on the Mac (sensitive and adult words, the blocklist, links and numbers, and
the local 9B's "suitable for a 7-year-old" judgment). Only then is it spoken word for word, after "我问了网上的另一个
AI，它说：". Otherwise the pet says "这个问题问问爸爸妈妈吧". Every call is listed by `pet-log` (kept 7 days),
there is a daily cap, and each spoken answer becomes a pending Q&A entry on the review page. To switch it on, the parent
adds to the local `settings.json` (never committed; the key can also be the `OPENAI_API_KEY` environment variable):

```json
"online_ai": {"enabled": true, "model": "<model id from the OpenAI pricing page>", "api_key": "<your key>", "daily_cap": 20}
```

Who can reach Kit: the server listens on `127.0.0.1` only, so nothing on the home network or the internet can connect
to it. The iPad reaches it through `tailscale serve`, which gives HTTPS inside the family's own tailnet (private,
encrypted, only devices signed in to the family account). Tailscale Funnel (public access) is off. Knowing the address
is not enough to use Kit.

## Install and run

Hardware: Mac mini M4, 16GB (Apple silicon). Software: macOS, Homebrew, Ollama, Python 3.12, uv, mlx-audio, ffmpeg.

```bash
git clone https://github.com/reybao/kit-home-agent.git && cd kit-home-agent
bash setup_mac_mini.sh                   # Homebrew packages, Ollama as a login agent, base models
uv sync                                  # Python dependencies
ollama create pet-chat-9b -f evals/modelfiles/pet-chat-9b.Modelfile   # the 9B chat model used at home
uv run python scripts/convert_kokoro.py  # convert the Kokoro v1.1-zh voice weights locally
uv run pet-library build                 # offline library from Wikimedia dumps downloaded first (see the top of src/curiosity_pet/library.py)
uv run pytest                            # 790 tests
```

Try it:

```bash
uv run pet --text                        # chat by typing in the terminal; uv run pet uses the microphone
uv run pet-server                        # the iPad page on http://127.0.0.1:8730
tailscale serve --bg 8730                # HTTPS for the iPad, inside your own tailnet only
```

Data lives outside the repository: `PET_DATA_DIR` (development default `~/pet-data-dev/`). Put local choices in
`settings.json` there, for example `{"chat_model": "pet-chat-9b"}`, plus the optional Telegram and online AI settings.

For everyday use and for parents:

```bash
scripts/install_services.sh              # LaunchAgents: web service, daily backup, downtime alert
uv run pet-review                        # review page for answers, on the Mac only
uv run pet-log --days 7                  # usage log, facts only
uv run python evals/acceptance.py        # nine checks: tests, service, ports, tailnet-only, deletion, repo scan
```
