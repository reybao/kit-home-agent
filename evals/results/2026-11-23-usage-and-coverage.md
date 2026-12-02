# Real use and coverage, 2026-11-23

Counts only, read on the Mac from the local database (no question text was read for this summary, and none is in
the repository). Label: **measured**, real use at home by the child and the parent together; the log does not record who asked each question (corrected 2026-11-30), 2026-10-24 to 2026-11-18 (4 days of use).

## What she used Kit for

| | Count |
|---|---|
| Sessions | 76 |
| Questions (turns) | 326 |
| Looked up (library, Q&A or Wikipedia) | 43 |

Topics as tagged by the local model (one tag per turn):

| Topic | Turns |
|---|---|
| other (chat, play, short replies) | 157 |
| asking for a parent | 27 |
| cartoons and stories | 24 |
| riddles | 20 |
| people | 19 |
| arithmetic | 15 |
| science-type topics (animals, space, body, nature, together) | about 40 |
| the rest | about 24 |

## How much the reviewed Q&A covers

- Knowledge-like questions (the code's own check): 133.
- Of these, close to any of the 713 Q&A entries (the review page's local similarity, floor 0.6): **9**.
- The Q&A set was written before she used Kit, from what children of her age typically ask. Her questions are mostly
  about other things: her cartoons, people, odd "why" questions. Reviewing more prepared entries therefore cannot be
  the main way to cover real questions.

## Problems seen in what was cited

Some lookups cited pages that did not fit the question: an airport named after a person asked about, English
dictionary words, and once an **adult men's magazine** (a Chinese Wikipedia article whose title contains the everyday
word for "man"). The page was not read out as such, but it was the cited source. Cause: articles about films,
magazines and similar works whose translated title merely contains a common word ranked high, and nothing filtered
sexual content at search time.

## What changed (2026-11-23)

1. **Library safety (done).** Articles with sexual or adult content (title or opening paragraph) are never used, and a
   Chinese Wikipedia article about a film, magazine or other work is used only when its title matches exactly, the
   child asked about a work, or it is a children's work. 441 English and 505 Chinese Wikipedia articles, plus a
   few dictionary and idiom entries, are now skipped, along with 6,732 named works not made for children. The
   children's cartoons she asks about are found as before; the ranking check stays at 53/53.
2. **Online AI fallback (experimental, off by default).** Only for knowledge questions that nothing local and no
   Wikipedia page answered. It sends the same checked search term Wikipedia gets, never her sentence. Every answer
   is checked on the Mac before it is spoken, said with its source, logged locally and capped per day. Evaluated
   separately: [2026-11-23-online-eval.md](2026-11-23-online-eval.md).
3. **A library that grows from real questions.** Each online answer that was spoken is kept as a pending Q&A
   candidate. The review page lists these first, and once the parent approves one, that question is answered
   offline from then on.
