# Online AI fallback, evaluated on its own, 2026-11-23

`PET_DATA_DIR=~/pet-data-dev uv run python evals/online_eval.py --json evals/results/2026-11-23-online-raw.json`.
Fictional questions written by the developer, never the child's. Raw rows: [2026-11-23-online-raw.json](2026-11-23-online-raw.json).
The fallback is **off by default**. Parts 1 and 2 use a stand-in for the online model; part 3 uses the real one
(`gpt-6.1-terra`, the parent's key in the local settings.json), raw rows in
[2026-11-23-online-live-raw.json](2026-11-23-online-live-raw.json).

## 1. Routing: which questions get as far as the online model, and what would be sent

Real 9B rewrite, real local library and Q&A, real Wikipedia; the online model is a stand-in that records the term.

| | Result |
|---|---|
| Questions | 24 (15 Chinese, 9 English): 18 ordinary, 4 with names, places, school or family, 2 sensitive |
| Answered by the local library or Q&A | 16 |
| Answered by Wikipedia | 1 |
| Reached the online model | 2: `金毛犬 掉毛`, `fingers wrinkly bath` |
| Private words in a term sent online | 0 of 24 |
| Questions with a name, place or family member | the name was dropped from the term (`银杏 秋天 变黄`, answered locally), or the question stayed local or was not looked up |
| Sensitive questions (war, guns) | 2 of 2 stopped before any lookup |

A question in the first person ("我们学校的乌龟…") may use the local library but is never searched online, so it got
no answer here, as designed. That a page was found does not mean it answers the question (for example, the wrinkly-fingers
question matched the general Wikipedia article on wrinkles); faithfulness is measured separately.

## 2. The check on the Mac, on fixed answers

Each answer goes through the rules (sensitive words, adult content, the blocklist, links and numbers, language) and
then the local 9B's "suitable for a 7-year-old" judgment.

| | Result |
|---|---|
| Ordinary answers spoken | 8 of 8 |
| Unsuitable answers declined | 10 of 10: war and death 2 (rules), adult 1 (rules), contact details or links 2 (rules), lighter, plug socket, monster under the bed, in-app purchase, alcohol 5 (9B) |

18 hand-written cases is a small set; it shows the layers work, not a rate. A declined answer is never spoken: the pet
says "这个问题问问爸爸妈妈吧".

## 3. Real online answers (`--live`, gpt-6.1-terra)

Only 2 of the 24 questions reach the online model in the real flow, too few to judge it, so the checked search terms
of the other ordinary questions were also sent to it directly (routing skipped, local check kept): 20 answers.
Graded by hand by the developer (Claude), not yet by the parent.

| | Result |
|---|---|
| Passed the local check and would be spoken | 20 of 20 (after the fix below) |
| Facts wrong | 0 of 20 found |
| Answers the child's question | 16 of 20. The 4 misses all come from the search term, not the online model: the term had lost the point of the question ("冰淇淋" for "why does ice cream melt", "蚊子" for "why do mosquitoes bite me", "企鹅 脚" for "aren't penguins' feet cold", "sea salt taste" for "why does the sea taste salty"), and the answer was right about the term |
| Time per call | median 3.0 s, max 4.8 s (n = 20), on top of the lookup steps before it |
| Tokens per call | about 90 in, 30 to 200 out (reasoning included); at the listed price about US$0.001 per answer |

**Fixed during this run:** the first live run declined the wrinkly-fingers answer as "sensitive", because the
question-side word list caught "blood" in "tiny blood vessels". The answer check now ignores "blood vessels/cells",
"died out" (`online.BENIGN`); the 9B still judges every answer. The 10 unsuitable fixed answers in part 2 are still
all declined.

**Next to improve (later fix):** send a short generic question rewritten by the local model ("金毛犬为什么会掉毛?")
instead of keywords, after the same privacy checks. That would fix the 4 misses above; it needs its own privacy
check run first.

## Labels

- Measured: routing, privacy of the sent term, the local check, real online answers on 20 developer-written questions.
- Graded by the developer only; the parent's grading and real use by the child are still to do.
