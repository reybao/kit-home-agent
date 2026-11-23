# Kit

**A private AI agent for kids, run at home.**

Kit is a program kitten on my daughter's iPad. She asks questions by voice in Chinese or English; speech recognition,
the language model, the reviewed offline library, the safety rules and speech synthesis all run on a 16GB Mac mini at
home. The model suggests, rules in code decide. A separate one-tap button reaches a parent.

Internal names (`curiosity_pet`, `pet-server`, `com.curiositypet.*`) keep the project's earlier working title.

- **Architecture and design (technical companion to the October 29 proposal)**: [docs/PROPOSAL.md](docs/PROPOSAL.md)
- **Rules (hard constraints, component stack, stage acceptance)**: [CLAUDE.md](CLAUDE.md)
- **Decision log and reasons for revisions**: [docs/DECISIONS.md](docs/DECISIONS.md)
- **Measured data**: [evals/results/](evals/results/)
- **Changes**: [CHANGELOG.md](CHANGELOG.md)

## Status (toward the final, 2026-11-23)

Each number says whether it is measured, simulated, or still to do.
- Answer faithfulness, retrieval and spoken answer graded separately on 32 questions: spoken right 23/32 at the
  midpoint, 30/32 on the final system with the real review state (unsupported "found it" 8/32 to 2/32);
  [summary](evals/results/2026-11-23-faithfulness-final-summary.md). Final report draft: [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md).
- Time, through the WebSocket on lookup questions (measured, synthesized voice): first sound 1.2 s median, 1.3 s max;
  the answer itself 7.8 s median, 8.9 s p90; [summary](evals/results/2026-11-22-latency-summary.md).
- Network, access, deletion (measured; deletion on a simulated clock): only Wikipedia, Telegram and (when switched
  on) the online AI are contacted, with 0 private words in 46 utterances; Kit is
  reachable only through the tailnet, and deleted text is now gone from the database file too;
  [summary](evals/results/2026-11-22-privacy-verification.md).
- Real use (measured, counts only): 326 questions in 76 sessions; only 9 of 133 knowledge-like questions were close
  to a prepared Q&A entry; one lookup had cited an adult magazine, now filtered;
  [usage and coverage](evals/results/2026-11-23-usage-and-coverage.md).
- Online AI fallback (experimental, off): 0 private words sent in 24 questions, 10/10 unsuitable answers declined and
  8/8 ordinary ones spoken by the local check; with the real model (gpt-6.1-terra) 20/20 answers passed, 0 facts
  wrong, 16/20 answered the question (the 4 misses were search terms that had lost the point), 3.0 s median per call;
  [evaluation](evals/results/2026-11-23-online-eval.md).
- One-command check: `uv run python evals/acceptance.py`.
- Still by hand: a phone outside the tailnet, a real Telegram message, reboot recovery, recognition on her own
  recordings, the supervised trial.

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
| Online AI fallback (experimental, off by default): only the checked search term is sent, the answer is checked on the Mac, said with its source, logged and capped; spoken answers become Q&A review candidates | `uv run python evals/online_eval.py` |
| Downtime alert: the parents get one Telegram message when Kit or Ollama stops answering for about 4 minutes, and one when it is back (no child data) | `uv run pet-watchdog --dry-run` |
| One-command acceptance checklist: tests, service, ports, tailnet-only, Host/Origin checks, deletion on disk, repo scan | `uv run python evals/acceptance.py` |
| 764 tests | `uv run pytest` |

Not done yet: daily planning and reminders, speech recognition accuracy on the child's recordings, installing the services under a dedicated user. See [CHANGELOG.md](CHANGELOG.md).

## Privacy

The child's voice, own words, conversation history, memory and mood never leave this machine (what may leave: checked
topic terms to Wikipedia, category-only Telegram messages to the parents, and, only if switched on, the same checked
term to the online AI fallback below). The repository contains no child data, recordings, databases or keys;
parent settings (contact info, family names, blocklist, Telegram bot settings) live in `settings.json` in the local data directory and are not committed. See section 11 of [docs/PROPOSAL.md](docs/PROPOSAL.md).

Online AI fallback (experimental, **off by default**). For a knowledge question that nothing local and no Wikipedia
page answered, Kit can ask an online model (OpenAI). It sends only the search term that the local model wrote and the
privacy rules cleared for Wikipedia, never her sentence, voice, history, names or places; sensitive questions stop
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

## Run

```bash
bash setup_mac_mini.sh                  # dependencies, models, baseline (Tailscale must be installed manually)
uv sync
uv run python scripts/convert_kokoro.py  # convert Kokoro v1.1-zh weights locally
uv run pytest
uv run pet --text                        # chat by typing in the terminal; uv run pet uses the microphone
uv run pet-server                        # iPad web service, then serve HTTPS with tailscale serve --bg 8730
uv run pet-log --days 7                  # parent view of the usage log (facts only, no judgments)
```

Hardware: Mac mini M4, 16GB. Software: macOS, Ollama, Python 3.12, uv, mlx-audio.
