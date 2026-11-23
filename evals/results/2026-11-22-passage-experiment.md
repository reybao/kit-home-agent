# Passage retrieval from full articles, 2026-11-22 (experiment, not shipped)

Question from the faithfulness evaluation ([summary](2026-11-22-faithfulness-summary.md)): the library keeps only each
article's opening paragraph, which held the answer for half of the questions. Would picking the passage that answers
the question, from the full article, fix that?

## Method

- Full article text for the 20 pages the evaluation's "why" questions landed on (9 Chinese, 11 English), read from the
  same Wikipedia dumps the library is built from (`evals/passage_experiment/extract_full.py`, by Wikidata id; Chinese
  converted to Simplified).
- Each article is split into windows of consecutive sentences (about 220 characters). One window is picked per question:
  - **keywords**: overlap of the question's content words, rarer words weighted more, and a bonus for cause words
    (因为, because) on "why" questions (`passage.py`);
  - **embeddings**: `qwen3-embedding:0.6b` (already installed, run by Ollama), all windows (`dense_passage.py`);
  - **hybrid**: the 30 best keyword windows, ordered by embedding similarity.
- The developer read each picked window and judged whether it answers the question. One run; 20 pages.

## Results

| Material given to the model | Holds the answer |
|---|---|
| Opening paragraph (the library today) | 8 of 20 (Chinese 6/9, English 2/11) |
| Keyword window | 2 of 11 (English only; not worth running further) |
| Embedding window, all windows | about 6.5 of 11 (English) |
| Hybrid window | about 9.5 of 20 |

Two answers are not in the article at all: the Moon page never says why the Moon is visible by day, and the Simple
English "Ocean" page never says why the sea is salty. More text cannot fix those.

## Time added (embedding model already loaded)

Hybrid: 0.3 to 1.0 s per English question and 1.5 to 2.5 s per Chinese question. Embedding every window: 2 to 26 s.

## Decision

Not shipped before the final:
- It would add 1 to 2.5 s to every library lookup, when median latency is already above the 3 s target.
- It would put a second model next to the 9B and speech models in 16 GB, which was already found too tight (2026-10-24).
- It needs the library rebuilt with full article text, from about 8 GB of dumps.
- Combined with the opening paragraph, the material would hold the answer for an estimated 13 of 20 pages, against 8
  today. Parent-approved answers reached 29 of 32 in the faithfulness evaluation, at no extra time.

Future work: store passages at build time with precomputed embeddings for the most-linked articles only, so the lookup
needs no embedding of the article at answer time.
