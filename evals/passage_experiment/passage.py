import math, re
from curiosity_pet.qa import _en_words, _zh_tokens

WHY = re.compile(r"为什么|为啥|怎么会|怎么回事|是怎么|什么原因|\bwhy\b|\bhow come\b|\bwhat (?:causes|makes)\b|\bhow (?:do|does|can|did)\b", re.I)
CAUSE = {"zh": re.compile(r"因为|由于|所以|因此|导致|造成|使得|是为了|原因|来自|源于"),
         "en": re.compile(r"\b(?:because|caused?|causes|due to|so that|therefore|which is why|comes? from|made when|is made|allows?|in order to)\b", re.I)}
SENT = re.compile(r"(?<=[。！？!?])|(?<=[.!?])\s+")

def words(text, lang):
    return _zh_tokens(text) if lang == "zh" else _en_words(text)

def passage(question, title, text, lang, budget=220):
    sents = [s.strip() for s in SENT.split(text) if s and s.strip() and len(s.strip()) > 8]
    if not sents:
        return "", 0.0
    sw = [words(s, lang) for s in sents]
    n = len(sents)
    q = words(question, lang)
    tw = words(title, lang)
    df = {w: sum(w in s for s in sw) for w in q}
    weight = {w: (0.3 if w in tw else 1.0) * math.log(1 + n / (1 + df[w])) for w in q}
    why = bool(WHY.search(question))
    best, best_score = "", -1.0
    for i in range(n):
        win, ws, j = "", set(), i
        while j < n and (not win or len(win) + len(sents[j]) <= budget):
            win += ("" if lang == "zh" else " ") + sents[j]; ws |= sw[j]; j += 1
        score = sum(weight[w] for w in q & ws)
        if why and CAUSE[lang].search(win):
            score *= 1.5
        score -= 0.01 * i
        if score > best_score:
            best, best_score = win.strip(), score
    return best, best_score
