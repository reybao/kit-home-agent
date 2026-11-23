# Answer faithfulness, 2026-11-22

Midpoint feedback: score page selection and the spoken answer separately, starting with the moon example. This is
that measurement, the change it led to, and the same measurement on the changed pet.

## Method

- 32 questions (16 Chinese, 16 English) in `evals/faithfulness_cases.json`, written by the developer (none of the
  child's own words). 24 have an answer in the Q&A seed library (with different wording from the entry); 8 do not
  (Goku, black hole, Great Wall, Pikachu in each language).
- `evals/faithfulness_eval.py` runs the pet's own lookup code (local library and local Q&A, no network) and the local
  9B model, then scores each answer on three layers:
  1. **Page right**: the material is about the topic.
  2. **Material holds the answer**: the text the model is given (the first 450 characters) answers the question.
  3. **Spoken right**: the answer is right for a 7-year-old and says nothing false.

  Plus **unsupported "found it"**: the pet says it found the answer in the library, but the claim is not in the material.
- **Which numbers are which.** The script scores automatically by phrase matching, but that turned out unreliable. The
  moon page contains "反射率" and "环绕", so it counted as holding the answer, which it does not. So every number below
  is a **manual grade by the developer**, who read each answer against the material (`*-grades.json`, with a note on
  each wrong answer). The automatic numbers are in the generated tables (`2026-11-22-faithfulness.md`,
  `2026-11-22-faithfulness-shipped.md`) for comparison only.
- **Limits.** This is one run per configuration with the model's default sampling, so single answers vary between runs.
  The developer wrote both the questions and the grades. A parent spot check of the graded tables is still to do.
- Timings are from this evaluation only: no speech recognition or synthesis, and the service was running alongside.
  End-to-end latency is measured separately (plan step 3).

## Before: four ways of answering (same 32 questions)

| Configuration | Page right | Material holds answer | Spoken right | Unsupported "found it" |
|---|---|---|---|---|
| Midpoint pet: library page retold, Q&A unused (all entries still pending) | 26/32 | 16/32 | 23/32 | 8/32 |
| Stricter retelling prompt, same material | 26/32 | 16/32 | 24/32 | 2/32 |
| Q&A entries treated as approved, retold by the model | 29/32 | 29/32 | 32/32 | 0/32 |
| Q&A entries treated as approved, read word for word (strict prompt otherwise) | 29/32 | 29/32 | 30/32 | 1/32 |

"Treated as approved" simulates the parent review of plan step 2. No entry has actually been approved yet.

### What the moon example showed

Question: "为什么月亮白天也会出现?"

- **Page right.** The library picked 月球 (the Moon), which is the right topic.
- **Material wrong.** The page's opening paragraph (size, origin, tidal locking) never says why the Moon is visible by
  day.
- **Answer wrong, and credited to the library.** The model said "我在小图书馆里查到" and then made up a reason: the Moon
  is far from the sun, or hiding beside it like hide-and-seek. The stricter prompt did not fix it. In the shipped run
  the model said "资料里没写" but then guessed the reason wrongly itself.
- **The English twin was never looked up.** "Why can we see the moon in the daytime?" was blocked by the privacy
  prefilter: "we" counted as talking about oneself.
- **The fix was already written.** The Q&A seed has a correct answer in both languages (zh-qa-279, en-qa-279), but
  every entry is still pending, so the pet never used it.

So the moon failure was not page selection. The material did not hold the answer, and the model filled the gap and
credited the library.

### Other findings

- **Half of the library pages do not hold the answer.** Only 16 of 32 do. The library keeps only each article's
  opening paragraph, and "why" questions are usually answered further down. A better retelling prompt cannot fix that.
- **Two wrong pages.** "大海的水为什么是咸的?" got the idiom 海水不可斗量, and "Why do people yawn?" got an Aesop fable.
- **Bad source text.** The English "Black hole" entry in the library is a vandalised Simple Wikipedia version
  ("-250C, the coldest object in the universe"), and the midpoint pet repeated it. This supports reviewing a small set
  rather than trusting the dump.
- **The prefilter skipped 4 questions:** both "baby teeth" questions, the English moon question, and "天为什么是蓝蓝的呀?",
  where no search term could be made.
- **Speed.** When a Q&A entry matched, reading it word for word was 1.9 s faster than having the model retell it. The
  median from question to ready-to-speak was 3.15 s against 5.05 s; the remaining time is mostly the model choosing
  among close Q&A candidates.

## Decision and changes

1. **Approved Q&A answers are said word for word**, after "我在小图书馆里查到:" / "I found it in my library:"
   (`pipeline.py`). Retold, they were also right in this run, but no longer exactly what the parent approved, and
   slower. Word for word, the parent's review is a guarantee rather than a hint.
2. **Stricter prompt for library pages** (`prompts.REFERENCE_NOTE`). The model first checks whether the material
   answers the question. If it does not, it says so ("小图书馆里没写这个" / "I couldn't find that in my library") and
   marks the rest as a guess. This cut unsupported "found it" from 8 to 2 of 32. It does not make the model's own
   knowledge right.
3. **First-person general questions may use the local library**, never the network (`lookup.py`, `privacy.py`).
4. **Close approved Q&A entries are still offered** when no search term can be made. Nothing is searched in that case.
5. **"小朋友" and "baby teeth" no longer count as family words**; "朋友" and "baby" alone still do.

Tests for each change: 732 passed.

## After: the shipped pet

| Shipped pet | Page right | Material holds answer | Spoken right | Unsupported "found it" |
|---|---|---|---|---|
| Today (Q&A not yet reviewed) | 27/32 | 16/32 | 26/32 | 1/32 |
| After the parent approves the entries used here | 29/32 | 29/32 | 32/32 | 0/32 |

This full run came before changes 4 and 5. The three affected questions were run again afterwards:

| Question | Result after changes 4 and 5 |
|---|---|
| "Why do kids lose their baby teeth?" | Now reaches the Teeth page, or the approved answer once reviewed. |
| "天为什么是蓝蓝的呀?" | Now offered to the Q&A judge, but the model judged it a different question from "为什么天空是蓝色的?". The answer was still right. |
| "小朋友为什么要换牙?" | Too far from "为什么会换牙?" to become a candidate; it got a dictionary entry (龆). |

So Q&A matching reaches 22 of 24 covered questions.

Moon, after the change: before the review the Chinese answer is still wrong, because the model's own guess is wrong.
Once zh-qa-279 is approved, the pet says the reviewed answer exactly. **The moon example is fixed by review, not by
prompting.**

## What this means for the next steps

- The parent review (plan step 2) is what makes answers right. The 21 entries this set matched are the first ones to
  review, along with the vandalised English "Black hole" entry.
- Questions outside the reviewed set still depend on the library's opening paragraph and the model's own knowledge.
  The pet now says when the library does not answer, but its guesses can still be wrong (6 of 32 before the review).
- Q&A matching misses rephrasings with extra words ("小朋友…"). Adding more alternative phrasings during review is the
  cheapest fix.
