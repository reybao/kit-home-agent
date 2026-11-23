import httpx, math, re, time
from passage import SENT
def windows(text, lang, budget=220):
    sents = [s.strip() for s in SENT.split(text) if s and s.strip() and len(s.strip()) > 8]
    out = []
    for i in range(len(sents)):
        win, j = "", i
        while j < len(sents) and (not win or len(win) + len(sents[j]) <= budget):
            win += ("" if lang == "zh" else " ") + sents[j]; j += 1
        out.append(win.strip())
    return list(dict.fromkeys(out))
def embed(texts):
    r = httpx.post("http://127.0.0.1:11434/api/embed", json={"model": "qwen3-embedding:0.6b", "input": texts, "keep_alive": "5m"}, timeout=120)
    r.raise_for_status(); return r.json()["embeddings"]
def cos(a, b):
    return sum(x*y for x, y in zip(a, b)) / (math.sqrt(sum(x*x for x in a)) * math.sqrt(sum(y*y for y in b)))
def dense_passage(question, title, text, lang):
    ws = windows(text, lang)[:120]
    t = time.perf_counter()
    q = embed(["Instruct: Given a child's question, find the passage that answers it\nQuery: " + question])[0]
    E = embed(ws)
    best = max(range(len(ws)), key=lambda i: cos(q, E[i]))
    return ws[best], time.perf_counter() - t, len(ws)

def hybrid_passage(question, title, text, lang, k=30):
    from passage import words
    import math as m
    ws = windows(text, lang)
    q = words(question, lang)
    scored = sorted(range(len(ws)), key=lambda i: -(len(q & words(ws[i], lang)) - 0.001 * i))[:k]
    cand = [ws[i] for i in sorted(scored)]
    t = time.perf_counter()
    E = embed(["Instruct: Given a child's question, find the passage that answers it\nQuery: " + question] + cand)
    best = max(range(len(cand)), key=lambda i: cos(E[0], E[i + 1]))
    return cand[best], time.perf_counter() - t
