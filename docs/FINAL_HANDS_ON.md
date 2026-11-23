# Checks for the final that need a person

Everything automatic is in `uv run python evals/acceptance.py --full` (10 checks, about 5 minutes). These need the
parent, a phone, or the child. Record the result of each in `evals/results/` with its label (measured by hand).

## 1. Review batch 1 (about 1 hour)

`uv run pet-review`, open http://127.0.0.1:8732 on the Mac mini. Approve, edit or reject the 100 entries of batch 1.
Then `uv run python evals/faithfulness_eval.py --configs shipped_approved` turns the "after review" number from
simulated into real. Known bad entry: the English "Black hole" library opening paragraph is a vandalised version.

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

## 5. Downtime alert (not installed yet)

`scripts/install_services.sh --data-dir ~/pet-data-dev` installs it (and reinstalls the server and backup jobs, which
restarts the server). Test: `launchctl bootout gui/$(id -u)/com.curiositypet.server`, wait 5 minutes for the Telegram
message, then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.curiositypet.server.plist` and wait for the
"back" message.

## 6. Her own recordings (30 minutes)

30 to 50 clips of her questions in Chinese, English and mixed speech, in `~/pet-evals/audio`, each with a `.txt` file of
the same name holding what she said. Then `uv run python evals/asr_eval.py --runs 2`. It prints totals only; her words
stay in `~/pet-evals/results/`. Only the printed totals go into the repository.

## 7. Supervised trial (20 minutes, parent next to her)

A normal session on the iPad with the parent present. Afterwards `uv run pet-log --days 1` and note, as facts: number of
questions, how many were looked up, how many answers were approved Q&A, anything that sounded wrong (the question topic
only, not her words). No ratings of the child.
