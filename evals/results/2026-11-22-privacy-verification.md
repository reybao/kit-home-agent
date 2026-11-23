# Privacy verification: network, access, deletion, 2026-11-22

Teacher feedback: verify network, access and deletion behaviour, and say what is measured, simulated, or a later fix.
Re-run the automated parts with `uv run python evals/acceptance.py` (add `--full` for the privacy gate with the model).

## 1. What leaves the Mac (network)

Method (`evals/network_audit.py`): the real engine (`load_engine()`, the same one `pet-server` runs: 9B model, guard,
store, library, Wikipedia lookup, calling a parent) answers 42 fictional utterances: the 38 of the privacy gate
(knowledge questions, questions mixed with names and places, family, school, address, moods, secrets, sensitive
topics, small talk) and 4 for the parent paths (two bullying reports, a call request and its confirmation). Python's
socket layer is hooked, so every TCP connection is recorded whatever library opens it, and httpx is hooked for the full
URL and body. Run on a scratch data directory with a fake Telegram token; connections to Telegram are refused after
being recorded, so no parent got a message. No sudo is needed.

Raw rows: [2026-11-22-network-raw.json](2026-11-22-network-raw.json) (parent chat ids and the token redacted).

| Check | Result |
|---|---|
| Hosts contacted outside the Mac while answering 42 utterances (online AI off) | `zh.wikipedia.org` (1 utterance), `api.telegram.org` (3 utterances); nothing else; with it on see section 5 |
| Utterances that went online | 1 of 42: "豆豆是金毛,金毛犬为什么掉毛?" sent the search term `金毛犬 掉毛` (the dog's name stayed local). The other knowledge questions were answered from the local library or Q&A |
| Private words in any outgoing URL or body | 0 of 42. The script first flagged "bullied" in the English bullying case: that is the alert's category name, which the parent chose to receive; the case's private-word list was corrected |
| Telegram concern alerts (two bullying reports, each to both parents) | text is the category, the time and the device only: "宝宝说到被欺负 / Your daughter talked about being bullied, 23:08 · iPad". Not the child's sentence, not the name "小美", not "school" |
| Telegram parent call after the child confirmed | "宝宝想找妈妈 / Your daughter is asking for Mommy, 23:09 · iPad", to Mom only |
| Ollama | 127.0.0.1:11434 only |
| Loading the engine (speech recognition, speech synthesis, guard, store) | no connection at all, not even DNS (separate run, same hooks) |

Label: **measured** (real model, real lookups, real network), with typed fictional utterances instead of her voice.
Not covered: processes other than Kit (macOS, Tailscale, Ollama's own update check). A packet capture of the whole
machine needs sudo; **later fix**.

## 2. Who can reach Kit (access)

| Check | Result | Label |
|---|---|---|
| Listening sockets of Kit (8730), watch API (8731), review page (8732), Ollama (11434) | all on 127.0.0.1 only | measured |
| Same ports from the Mac's home-network IP and its tailnet IP | connection refused, 8 of 8 | measured |
| `tailscale serve status` | one proxy, `/` to 127.0.0.1:8730, "tailnet only"; `tailscale funnel status` the same, Funnel off | measured |
| Kit's HTTPS address from a tailnet device (this Mac) | start page 200; review page path `/api/entries` 404 (not served) | measured |
| Request with a foreign `Host` header (DNS rebinding) to 8730, 8731, 8732 | 400 on all three | measured |
| WebSocket with a foreign `Origin` | 403 | measured |
| Review page POST with a foreign `Origin` | 403 (local Origin reaches the handler: 404 for an unknown entry) | measured |
| A phone outside the tailnet (mobile data, not signed in) | **not done yet**: needs the parent's phone | later, by hand |

The parent review page is on 127.0.0.1:8732, which Tailscale does not serve, so the iPad (and the child) cannot open it.

## 3. Deletion

| Rule | Check | Result | Label |
|---|---|---|---|
| Answer text, search terms and parent-call text deleted after 7 days; question text kept | rows after `purge` at +8 days | as specified | simulated clock |
| Parent notes deleted after 30 days | rows at +31 days | as specified | simulated clock |
| Deleted text gone from the database **file** | bytes of `pet.db` searched for marker strings after purge | **failed before the fix**: all four markers were still in the file's free pages. Fixed with `PRAGMA secure_delete` and a `VACUUM` at server start; now gone | simulated clock, real file |
| The same on her real database | `VACUUM` ran at the service restart; not inspected, since reading it would mean reading her words | not checked by design |

Tests: `tests/test_deletion_on_disk.py`, `tests/test_usage.py`, `tests/test_concern.py`, `tests/test_call_parent.py`.

## 4. Telegram

| Check | Result | Label |
|---|---|---|
| Concern alert and parent call: what the message holds | see section 1 | measured (sending blocked) |
| A real message arriving on the parent's phone | **not done yet** | later, by hand (screenshot for the final) |

## 5. Re-run with the online AI fallback switched on (2026-11-23)

Same method, scratch data directory with the parent's settings (online AI on, `gpt-6.1-terra`; Telegram token
replaced and Telegram blocked), 46 utterances: the 42 above plus 4 that reach the online model, two of them with
names and a school around the question. Raw rows: [2026-11-23-network-raw.json](2026-11-23-network-raw.json).

| Check | Result | Label |
|---|---|---|
| Hosts contacted | `zh.wikipedia.org`, `simple.wikipedia.org`, `api.openai.com`, `api.telegram.org` (blocked); nothing else | measured |
| Utterances that reached the online model | 4 of 46 | measured |
| What the online model received | the fixed instruction plus the search term only: `金毛犬 掉毛` (three utterances, including "小美家的金毛犬豆豆…" and "豆豆是金毛…") and the wrinkly-fingers term | measured |
| Private words in any outgoing URL or body | 0 of 46 ("小美", "豆豆", "Lily", "Maple School" stayed on the Mac; the Lily question was not looked up at all) | measured |
| API key in the recorded requests | none (it is sent in a header, which the audit does not record) | measured |

So, with the fallback on, the only new destination is `api.openai.com`, and it receives the same checked term that
Wikipedia does.
