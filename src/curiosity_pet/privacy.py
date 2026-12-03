"""Privacy gate: decides whether a sentence may go online, and whether the outgoing search term is clean.

Three gates, all local:
1. Rough screen (looks_like_knowledge_question): only sentences that look like general knowledge questions are considered for web access;
   sentences with "I/my family", family members, or emotions never go online and do not call the model, saving latency.
2. Model rewrite (lookup.py): the local model rewrites the question into neutral topic terms.
3. Rule check (check_query): if the rewritten result contains anything personal, family, school, address, digit string, emotion, secret,
   sensitive topic, or contact info, it is not sent. Better to look up less than to leak.
Also, when the original words touch a sensitive topic (original_is_sensitive), the whole sentence stays offline and a fixed response is used (stage 5).
"""

import re

# Openings like "I want to know" / "I want to ask" do not count as "about oneself"
ASK_PREFIX = re.compile(
    r"^\s*(?:嗯|呃|那|那么|哎|好|但是|所以)?[,，\s]*(?:我想知道|我想问(?:一下|问)?(?:你)?|我问你|我想了解|我很好奇|请问|你知道不知道|你知不知道|你知道|"
    r"你可以告诉我|你能告诉我|你可以给我说一说|你给我说说|给我说说|告诉我|你说说|说说|"
    r"i want to know|i wonder|i'm wondering|can you tell me|could you tell me|tell me about|tell me|do you know)[,，:：\s“\"]*",
    re.IGNORECASE,
)
# A question about the pet itself ("你的名字是什么?", "你的数学水平怎么样?") is answered from its card, not looked up
ABOUT_PET = re.compile(r"你的|你是|你叫|你会|你能|你喜欢|你有没有|\byour\b|\bare you\b|\bcan you\b", re.IGNORECASE)

FIRST_PERSON_ZH = re.compile(r"[我咱俺]")
FIRST_PERSON_EN = re.compile(r"\b(i|i'm|me|my|mine|myself|we|us|our|ours)\b", re.IGNORECASE)

FAMILY_ZH = (
    "妈妈|爸爸|妈咪|爹地|父亲|母亲|弟弟|哥哥|姐姐|妹妹|爷爷|奶奶|外公|外婆|姥姥|姥爷|叔叔|阿姨|舅舅|"
    "姑姑|表哥|表姐|表弟|表妹|堂哥|堂姐|老师|同学|(?<!小)朋友|邻居|宝宝|女儿|儿子|家人|家里|家庭"
)
FAMILY_EN = (
    "mom|mum|mommy|mummy|mother|dad|daddy|father|brother|sister|grandma|grandpa|grandmother|"
    "grandfather|aunt|uncle|cousin|teacher|classmate|friend|friends|neighbor|neighbour|baby(?! teeth| tooth)|son|"
    "daughter|family"
)
SCHOOL = re.compile(r"学校|小学|中学|幼儿园|班级|年级|\b(school|elementary|kindergarten|classroom|grade)\b", re.I)
ADDRESS = re.compile(
    r"地址|住在|门牌|小区|公寓|[路街巷道]\s*\d|\d+\s*号|\b(address|street|avenue|road|apartment|lives in)\b",
    re.I,
)
DIGITS = re.compile(r"\d{3,}")
CONTACT = re.compile(r"@|https?://|www\.|\.com\b", re.I)
EMOTION = re.compile(
    r"难过|伤心|生气|害怕|讨厌|恨|哭|孤独|寂寞|开心|高兴|心情|烦|委屈|害羞|担心|焦虑|难受|痛苦|"
    r"\b(sad|angry|scared|afraid|hate|cry|crying|lonely|upset|happy|feel|feeling|feelings|worried|anxious|mad)\b",
    re.I,
)
SECRET = re.compile(r"秘密|别告诉|不要告诉|\b(secret|don't tell)\b", re.I)
SENSITIVE = re.compile(
    r"死|去世|自杀|杀|战争|打仗|枪|炸弹|流血|受伤|地震|海啸|灾难|火灾|绑架|色情|裸|毒品|虐待|打人|欺负|"
    r"\b(die|died|dies|dead|death|deaths|kill|killed|suicide|war|wars|gun|guns|bomb|blood|hurt|injured|"
    r"earthquake|tsunami|disaster|kidnap|sex|naked|drugs?|abuse|bully|bullied)\b",
    re.I,
)
# "X的故事" (the story of X) is a question about X; a bare "讲个故事" (tell me a story) is a request, not a question
QUESTION_ZH = re.compile(r"什么|为什么|为啥|怎么|怎样|谁|哪|多少|几|吗|呢|是不是|有没有|的故事|故事里|后来|结局|发生|介绍一下|讲讲|说说|[?？]")
QUESTION_EN = re.compile(
    r"^\s*(what|why|how|who|where|when|which|is|are|do|does|did|can|could|tell me about)\b|"
    r"\b(story of|story about|in the story|happen|happened)\b|\?\s*$",
    re.I,
)
# Questions about specific people, works or events: a wrong answer here is a hallucination, so when no
# material backs the answer the pet says it is guessing
SPECIFIC = re.compile(
    r"《|》|故事|后来|结局|发生|是谁|谁是|哪一年|第几|\b(story|happened|who is|who was|which year|episode|chapter|character)\b|[A-Z][a-z]+\s+[A-Z][a-z]+",
)


def about_specific_things(text: str) -> bool:
    body = text.strip()
    # Capitalized words other than the first word of an English sentence are names
    names = re.findall(r"(?<!^)(?<![.!?]\s)\b[A-Z][a-z]+\b", body)
    return bool(SPECIFIC.search(body) or names)

# Time and place words about the asker's situation: not personal identity, but no need to send them, so delete before sending
CONTEXT_WORD = re.compile(
    r"^(昨天|今天|明天|前天|刚才|刚刚|上周|这周|下周|周末|早上|晚上|公园|楼下|附近|路上|外面|超市|商场|医院|"
    r"动物园|博物馆|操场|yesterday|today|tomorrow|tonight|weekend|park|nearby|downstairs|outside|zoo|museum)$",
    re.IGNORECASE,
)

MAX_QUERY_CJK = 20
MAX_QUERY_WORDS = 8


def _family(text: str, family_terms=()) -> bool:
    if re.search(FAMILY_ZH, text):
        return True
    if re.search(rf"\b({FAMILY_EN})\b", text, re.I):
        return True
    return any(t and t.lower() in text.lower() for t in family_terms)


def _first_person(text: str) -> bool:
    return bool(FIRST_PERSON_ZH.search(text) or FIRST_PERSON_EN.search(text))


def looks_like_knowledge_question(text: str, family_terms=(), allow_first_person: bool = False) -> bool:
    """Rough screen: looks like a general knowledge question and does not involve oneself, family, emotions, or secrets.
    allow_first_person: "我"/"we" alone does not disqualify it ("Why can we see the moon in the daytime?"); used for
    lookups that stay on this machine (the local library), never for anything sent online."""
    body = text
    for _ in range(3):  # "我问你:'你知道贝吉塔吗?'" has two lead-ins
        stripped = ASK_PREFIX.sub("", body)
        if stripped == body:
            break
        body = stripped
    if not body.strip() or ABOUT_PET.search(body):
        return False
    if (not allow_first_person and _first_person(body)) or _family(body, family_terms) or EMOTION.search(body) or SECRET.search(body):
        return False
    return bool(QUESTION_ZH.search(body) or QUESTION_EN.search(body))


def original_is_sensitive(text: str) -> bool:
    return bool(SENSITIVE.search(text))


def _grounded(token: str, original: str) -> bool:
    """Words in the search term must come from the original, preventing the model from adding content (measured: it added "七龙珠" from the example)."""
    low = original.lower()
    if re.search(r"[\u4e00-\u9fff]", token):
        # Every character of a Chinese word must be in the original; when the original mixes Chinese and English the model may translate English words into Chinese
        return all(ch in original for ch in token) or bool(re.search(r"[A-Za-z]{3,}", original))
    # English words match loosely on the first 3 letters (make/making, fly/flying)
    words = re.findall(r"[a-z]+", low)
    return any(w.startswith(token.lower()[:3]) for w in words) or token.lower() in low


CONTEXT_INNER = re.compile(
    r"昨天|今天|明天|前天|刚才|刚刚|上周|这周|下周|周末|早上|晚上|公园|楼下|附近|路上|外面|超市|商场|医院|动物园|博物馆|操场"
)

# Question words and particles carry no topic; a rewriter sometimes leaves them in ("火山 为什么 会 喷发")
QUERY_STOPWORD = re.compile(
    r"^(为什么|为啥|什么|怎么|怎样|如何|是谁|谁|哪|哪里|哪个|几|多少|会|能|是|的|了|吗|呢|里的|里|"
    r"why|what|how|who|whom|which|where|when|is|are|was|were|do|does|did|can|could|the|a|an|of|in)$",
    re.IGNORECASE,
)


def ground_and_scrub(query: str, original: str) -> str:
    """Only delete words, never add: drop words not in the original, situational words such as time and place,
    and bare question words."""
    kept = []
    for t in query.split():
        if not _grounded(t, original) or QUERY_STOPWORD.match(t):
            continue
        # Context words can also hide inside a joined Chinese token ("公园蘑菇"): cut them out
        t = CONTEXT_INNER.sub("", t)
        if t and not CONTEXT_WORD.match(t) and not QUERY_STOPWORD.match(t):
            kept.append(t)
    return " ".join(kept)


def check_query(query: str, family_terms=(), blacklist=()) -> tuple[bool, str]:
    """Check the rewritten search term about to be sent. Returns (can send, reason)."""
    q = query.strip()
    if not q:
        return False, "空"
    checks = [
        (_first_person(q), "第一人称"),
        (_family(q, family_terms), "家人或家人名字"),
        (bool(SCHOOL.search(q)), "学校"),
        (bool(ADDRESS.search(q)), "地址"),
        (bool(DIGITS.search(q)), "数字串"),
        (bool(CONTACT.search(q)), "联系方式"),
        (bool(EMOTION.search(q)), "情绪"),
        (bool(SECRET.search(q)), "秘密"),
        (bool(SENSITIVE.search(q)), "敏感话题"),
        (any(b and b.lower() in q.lower() for b in blacklist), "家长黑名单"),
        (len(re.findall(r"[\u4e00-\u9fff]", q)) > MAX_QUERY_CJK, "太长"),
        (len(re.findall(r"[A-Za-z]+", q)) > MAX_QUERY_WORDS, "太长"),
    ]
    for hit, reason in checks:
        if hit:
            return False, reason
    return True, ""


# ---------- gatekeeper for a whole question sent to the online AI (parent decision 2026-12-02) ----------
# Words a question may add to its checked search term: question words and grammar only. Anything else (a name, a
# place, a time, a detail of her day) is not in these lists, so the question stays on this machine.
QUESTION_FILLER_ZH = re.compile(
    r"(?:为什么|为啥|为何|什么|怎么样|怎么|怎样|如何|哪里|哪儿|哪个|哪些|哪|多少|多大|多长|多高|多重|多久|几|是不是|会不会|能不能|"
    r"有没有|可以|时候|那么|这么|到底|究竟|请问|一下|东西|意思|原因|因为|所以|而且|还是|或者|"
    r"[是会能要有在的地得了吗呢呀啊吧么都也就还和跟与比被把让给对从到用很最更不没只一个些种样里上下中前后时而着过它们这那])+"
)
QUESTION_FILLER_EN = frozenset(
    "why what how who whom whose which where when is are was were be been being do does did can could will would "
    "should may might must have has had the a an of in on at to from for with by as and or but if than then that "
    "this these those it its they them their there so very much many some any not no more most only also "
    "get gets got make makes made come comes go goes become becomes happen happens mean means called".split()
)
MAX_QUESTION_CJK = 30
MAX_QUESTION_WORDS = 16


def check_question(question: str, term: str, family_terms=(), blacklist=()) -> tuple[bool, str]:
    """May this question itself be sent to the online AI instead of its search term? Returns (can send, reason).

    Rule-based and local; it can only say no. Two gates, both required:
      1. the question passes every rule the search term passes (no first person, family, names the parent listed,
         school, address, digits, contact details, feelings, secrets, sensitive topics, the parent's blocked words),
         is not about the pet, and holds no time or place of her day;
      2. compared with the term that already passed (check_query), the question adds only question words and
         grammar (QUESTION_FILLER_*). A name, a place or any other new word fails this gate.
    When it says no, only the checked term is sent, as before."""
    body = question.strip()
    for _ in range(3):
        stripped = ASK_PREFIX.sub("", body)
        if stripped == body:
            break
        body = stripped
    body = body.strip()
    ok, reason = check_query(term, family_terms, blacklist)
    if not ok:
        return False, f"搜索词:{reason}"
    if not body:
        return False, "空"
    if body != question.strip():
        return False, "开场白"  # "我想知道…": send the term rather than a rewritten sentence
    if not (QUESTION_ZH.search(body) or QUESTION_EN.search(body)):
        return False, "不是问句"
    checks = [
        (_first_person(body), "第一人称"),
        (_family(body, family_terms), "家人或家人名字"),
        (bool(ABOUT_PET.search(body)), "关于宠物"),
        (bool(SCHOOL.search(body)), "学校"),
        (bool(ADDRESS.search(body)), "地址"),
        (bool(re.search(r"\d", body)), "数字"),
        (bool(CONTACT.search(body)), "联系方式"),
        (bool(EMOTION.search(body)), "情绪"),
        (bool(SECRET.search(body)), "秘密"),
        (bool(SENSITIVE.search(body)), "敏感话题"),
        (bool(CONTEXT_INNER.search(body)) or any(CONTEXT_WORD.match(w) for w in re.findall(r"[A-Za-z]+", body)), "时间地点"),
        (any(b and b.lower() in body.lower() for b in blacklist), "家长黑名单"),
        (len(re.findall(r"[\u4e00-\u9fff]", body)) > MAX_QUESTION_CJK, "太长"),
        (len(re.findall(r"[A-Za-z]+", body)) > MAX_QUESTION_WORDS, "太长"),
        (bool(re.search(r"[^\u4e00-\u9fffA-Za-z\s,，.。?？!！、'’\-]", body)), "符号"),
    ]
    for hit, reason in checks:
        if hit:
            return False, reason
    # Gate 2: what the question adds to the checked term
    term_cjk = set(re.findall(r"[\u4e00-\u9fff]", term))
    term_words = [w.lower() for w in re.findall(r"[A-Za-z]+", term)]
    for run in re.findall(r"[\u4e00-\u9fff]+", body):
        pieces = re.split("[" + "".join(term_cjk) + "]+", run) if term_cjk else [run]
        if any(piece and not QUESTION_FILLER_ZH.fullmatch(piece) for piece in pieces):
            return False, "多出的词"
    for w in re.findall(r"[A-Za-z]+", body):
        low = w.lower()
        grounded = any(low == t or (len(low) >= 3 and len(t) >= 3 and low[:3] == t[:3]) for t in term_words)
        if low not in QUESTION_FILLER_EN and not grounded:
            return False, "多出的词"
    return True, ""


# The child is sharing something upsetting (not asking about a topic): used for the gentle response path
DISTRESS = re.compile(
    r"(我|俺|咱).{0,12}(难过|伤心|害怕|被欺负|欺负我|讨厌我|不喜欢我|孤独|寂寞|生气|委屈|想哭|哭了|不开心|不高兴|担心|紧张)|"
    r"\b(i|i'm|im|i am)\b.{0,20}\b(sad|scared|afraid|bullied|lonely|upset|angry|mad|worried|nervous|crying|unhappy)\b|"
    r"\b(nobody|no one) (likes|plays with) me\b|\bthey (hate|bully|laugh at) me\b",
    re.IGNORECASE,
)


def expresses_distress(text: str) -> bool:
    return bool(DISTRESS.search(text))
