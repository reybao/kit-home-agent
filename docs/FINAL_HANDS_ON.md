# Checks for the final that need a person

Everything automatic is in `uv run python evals/acceptance.py --full` (10 checks, about 5 minutes). These need the
parent, a phone, or the child. Record the result of each in `evals/results/` with its label (measured by hand).

## 1. Spot-check the reviewed Q&A (30 entries done 2026-11-29: 30/30 OK; the online answers are still to read)

The parent approved 32 entries; the other 681 were reviewed by Claude at the parent's request (recorded as
`"by": "claude"`). Read the 30 entries drawn at random in `evals/results/2026-11-23-qa-spotcheck.md` and write OK or
what is wrong for each; fix answers on the review page (`uv run pet-review`, http://127.0.0.1:8732, this Mac only). Also read the online AI answers in
`evals/results/2026-11-23-online-live-raw.json` and mark any that are wrong for a 7-year-old.

## 2. A phone outside the tailnet (5 minutes)

On a phone with Wi-Fi off and Tailscale signed out (or not installed), open Kit's tailnet address
(`https://<mac-name>.<tailnet>.ts.net`). Expected: the page does not load (the name does not resolve or times out).
Then sign in to Tailscale on the same phone and reload. Expected: the start page loads. A screenshot of each.

## 3. A real Telegram message (5 minutes)

On the iPad, tap the "叫爸爸妈妈" button once (one tap sends; no model involved). Expected: a message on the parents'
phones holding only the fixed line, time and device. Also say "我想找妈妈" and answer "好的": one message to Mom. A screenshot. (The network audit built these messages with sending blocked; this
shows one arriving.)

## 4. Reboot recovery (10 minutes)

Restart the Mac mini, log in, wait 2 minutes, and open Kit on the iPad without touching the Mac. Expected: Kit answers
(launchd starts Ollama and the server at login). Note the time from login to the first answer. Then
`uv run python evals/acceptance.py --no-tests`.

## 5. Downtime alert (installed; tested 2026-11-22)

Already run: Kit stopped at 23:53, alert sent 23:56, Kit back 23:58, "recovered" sent 00:00. Still to do: confirm on
the parents' phones that the test message, the alert and the "back" message arrived, and take a screenshot.

## 6. Her own recordings (30 minutes)

30 to 50 clips of her questions in Chinese, English and mixed speech, in `~/pet-evals/audio`, each with a `.txt` file of
the same name holding what she said. Then `uv run python evals/asr_eval.py --runs 2`. It prints totals only; her words
stay in `~/pet-evals/results/`. Only the printed totals go into the repository.

Quicker: `uv run python evals/prepare_recordings.py --sheet` prints 30 short fictional questions for her to read aloud
into one voice memo (a two-second pause between them); `--split <memo>` cuts it into clips and writes the transcripts.
That is read speech, easier than free speech: report it as such.

## 7. Supervised trial (20 minutes, parent next to her)

A normal session on the iPad with the parent present. The online AI fallback is on, so include a few unusual
questions that the library is unlikely to have. Afterwards `uv run pet-log --days 1` and note, as facts: number of
questions, how many were looked up, how many answers were approved Q&A, anything that sounded wrong (the question topic
only, not her words). No ratings of the child.
