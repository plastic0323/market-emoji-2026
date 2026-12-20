"""小型詞條檢索：別名命中優先，再補產業退回與通用詞條。"""
import re
from .storage import read_json


def matches(text, alias):
    if alias.isascii():
        return bool(re.search(r"(?<![A-Za-z0-9_])" + re.escape(alias) + r"(?![A-Za-z0-9_])", text, re.I))
    return alias.casefold() in text.casefold()


def retrieve(text, limit=16):
    entries = read_json("data/emoji_dictionary.json")
    scored = [(sum(matches(text, a) for a in e["aliases"]), e) for e in entries]
    hits = [e for score, e in sorted(scored, key=lambda x: x[0], reverse=True) if score]
    wanted = {e.get("fallback") for e in hits} | {"company", "technology", "rise", "fall", "flat"}
    fallback = [e for e in entries if e["id"] in wanted and e not in hits]
    return (hits + fallback)[:limit]
