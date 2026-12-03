# Answer faithfulness on the final system, 2026-11-23

Same 32 developer-written questions and method as
[2026-11-22-faithfulness-summary.md](2026-11-22-faithfulness-summary.md), run on the shipped configuration with the real
review state (713 Q&A approved: 32 by the parent, 681 by an AI assistant), after the Chinese Q&A matching and library safety
changes. Local library and Q&A only (no network). Graded by hand by the developer: [grades](2026-11-23-faithfulness-final-grades.json);
generated table and answers: [2026-11-23-faithfulness-final.md](2026-11-23-faithfulness-final.md).

| Run | Page right | Material holds answer | Spoken right | Unsupported "found it" |
|---|---|---|---|---|
| Midpoint pet (2026-11-22 summary, manual) | 26/32 | 16/32 | 23/32 | 8/32 |
| 2026-11-23 morning, real review state (manual) | 30/32 | 30/32 | 29/32 | 0/32 |
| **2026-11-23 final** (manual) | **32/32** | **31/32** | **30/32** | **2/32** |

- The two questions missed before now reach their Q&A answers: "天为什么是蓝蓝的呀?" and "小朋友为什么要换牙?".
- The two wrong answers are both the model retelling a library page: Pikachu called a "big mouse" (not on the
  page), and a Great Wall length that is not in the kept paragraph. Both said "I found it". Approved Q&A answers,
  spoken word for word, had no errors.
- One run per configuration with default sampling, so single model-retold answers vary between runs (the Pikachu
  answer was right in the morning run). The developer wrote the questions and the grades; a parent check is to do.
