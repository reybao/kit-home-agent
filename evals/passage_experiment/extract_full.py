import json, sqlite3, sys, os
from multiprocessing import Pool
from pathlib import Path
from curiosity_pet.library import iter_docs
SRC = Path(os.path.expanduser("~/pet-data-dev/library/src"))
OUT = Path(sys.argv[1])
LANG = sys.argv[2] if len(sys.argv) > 2 else "en"
pages = [("zh","月球"),("zh","雷"),("zh","猫"),("zh","企鹅"),("zh","鱼"),("zh","叶"),("zh","哈欠"),("zh","长颈鹿"),("zh","恐龙"),
         ("zh","孙悟空 (七龙珠)"),("zh","黑洞"),("zh","长城"),("zh","皮卡丘"),("zh","天空"),("zh","海水"),("zh","乳牙"),
         ("en","Moon"),("en","Sky"),("en","Thunder"),("en","Ocean"),("en","Cat"),("en","Giraffe"),("en","Penguin"),("en","Fish"),
         ("en","Dinosaur"),("en","Leaf"),("en","Yawn"),("en","Goku"),("en","Black hole"),("en","Great Wall of China"),("en","Pikachu"),("en","Seawater"),("en","Teeth")]
db = sqlite3.connect(os.path.expanduser("~/pet-data-dev/library/library.db"))
want = {}
for lang, t in pages:
    r = db.execute("select qid from docs where lang=? and title=? and source='wikipedia'", (lang, t)).fetchone()
    if r and r[0] and lang == LANG: want[r[0]] = (lang, t)  # en and zh share Wikidata ids: one language per run
    else: print("no qid", lang, t)
def scan(path):
    lang = "en" if "simplewiki" in path.name else "zh"
    out = {}
    for d in iter_docs(path):
        q = d.get("wikibase_item")
        if q in want and want[q][0] == lang:
            out[q] = d.get("text", "")
    return out
if __name__ == "__main__":
    files = sorted(SRC.glob("*wiki_content-*.json.bz2"))
    with Pool(len(files)) as p:
        res = {}
        for r in p.imap_unordered(scan, files): res.update(r)
    OUT.write_text(json.dumps({f"{want[q][0]}|{want[q][1]}": t for q, t in res.items()}, ensure_ascii=False))
    print("found", len(res), "of", len(want))
