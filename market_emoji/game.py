"""共同題目格式、驗證及判分；不依賴 UI 或模型供應商。"""
import copy
import random
import re
from urllib.parse import urlparse

import emoji

FIELD_IDS = ["subject", "event", "target", "result"]
LABELS = ["主體", "事件", "影響對象", "結果"]


def require_text(value, name, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} 必須是非空文字，且不超過 {limit} 字。")


def safe_url(value):
    return isinstance(value, str) and urlparse(value).scheme in ("https", "http") and bool(urlparse(value).netloc)


def field_labels(q):
    return q.get("labels", LABELS)


def validate_question(q):
    if not isinstance(q, dict):
        raise ValueError("題目必須為物件。")
    labels = field_labels(q)
    if not isinstance(labels, list) or len(labels) != 4:
        raise ValueError("需要四個欄位名稱。")
    for label in labels:
        require_text(label, "欄位名稱", 30)
    fields = q.get("fields")
    if not isinstance(fields, list) or [f.get("id") for f in fields if isinstance(f, dict)] != FIELD_IDS:
        raise ValueError("題目需要依序提供四個欄位。")
    for i, f in enumerate(fields):
        for name in ("emoji", "answer", "explanation", "level"):
            require_text(f.get(name), name)
        if f["level"] not in (("entity", "category") if i == 0 else (FIELD_IDS[i],)):
            raise ValueError("欄位答案層級不符。")
        # 單獨區域指示字元（如 🇳）不是完整旗幟，但允許作為首字母。
        residual = emoji.replace_emoji(f["emoji"], replace="")
        has_emoji = bool(emoji.emoji_list(f["emoji"]) or re.search(r"[\U0001F1E6-\U0001F1FF]", f["emoji"]))
        words = re.findall(r"[A-Za-z]+", residual)
        residual = re.sub(r"[\U0001F1E6-\U0001F1FF\sA-Za-z0-9×+＝=→←↔️✖️.,!?%$:/()\[\]{}<>_＆&—–\-]", "", residual)
        if residual or not has_emoji or any(len(w) > 3 for w in words) or sum(map(len, words)) > 8 or len(f["emoji"]) > 64:
            raise ValueError("謎面需由 Emoji 主導，可含少量字母、數字和標點，不能直接寫出答案。")
        options = f.get("options")
        if not isinstance(options, list) or not 3 <= len(options) <= 4:
            raise ValueError("每欄需要 3–4 個選項。")
        for option in options:
            require_text(option, "選項", 100)
        if len(set(options)) != len(options) or f["answer"] not in options:
            raise ValueError("選項重複或缺少正解。")
    connectors = q.get("connectors")
    if not isinstance(connectors, list) or len(connectors) != 3:
        raise ValueError("需要三個連接詞。")
    for value in connectors:
        if not isinstance(value, str) or len(value) > 30:
            raise ValueError("連接詞須為 30 字內文字，可為空字串。")
    hints = q.get("hints")
    if not isinstance(hints, list) or not 1 <= len(hints) <= 3:
        raise ValueError("需要 1–3 則提示。")
    for hint in hints:
        require_text(hint, "提示", 300)
    require_text(q.get("background"), "背景")
    source = q.get("source", {})
    require_text(source.get("title"), "來源標題", 500)
    if source.get("url") and not safe_url(source["url"]):
        raise ValueError("來源網址必須為 http(s)。")
    return q


def new_round(question):
    q = copy.deepcopy(validate_question(question))
    for field in q["fields"]:
        random.shuffle(field["options"])
    return {"question": q, "hints_used": 0, "submitted": False, "result": None}


def sentence(q, choices):
    words = [str(c) if c else f"〔{field_labels(q)[i]}〕" for i, c in enumerate(choices)]
    return words[0] + "".join(c + w for c, w in zip(q["connectors"], words[1:])) + "。"


def submit(round_state, choices):
    if round_state["submitted"]:
        return round_state
    q = round_state["question"]
    if len(choices) != 4 or any(c not in f["options"] for c, f in zip(choices, q["fields"])):
        raise ValueError("請先完成四欄選擇。")
    state = copy.deepcopy(round_state)
    correct = [c == f["answer"] for c, f in zip(choices, q["fields"])]
    state["submitted"] = True
    state["result"] = {"correct": correct, "choices": list(choices),
                       "score": max(0, sum(correct) * 25 - state["hints_used"] * 10)}
    return state
