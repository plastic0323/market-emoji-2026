"""模型輸出的確定性格式整理。只修容器與排版，不補新聞、答案或選項。"""
import copy
import json
import re

from .game import FIELD_IDS


def parse_json_object(text):
    if not isinstance(text, str):
        raise ValueError("模型輸出不是文字。")
    text = text.strip().lstrip("\ufeff")
    fenced = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.S | re.I)
    if fenced:
        text = fenced.group(1).strip()
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("模型輸出不是 JSON 物件。")
    return value


def ordered_fields(value, repairs):
    if isinstance(value, dict) and set(value) == set(FIELD_IDS) and all(isinstance(v, dict) for v in value.values()):
        fields = [{**value[name], "id": name} for name in FIELD_IDS]
        repairs.append("已將以欄位名稱分組的資料轉成四格列表。")
    elif isinstance(value, list) and len(value) == 4 and all(isinstance(v, dict) for v in value):
        fields = copy.deepcopy(value)
    else:
        raise ValueError("模型沒有提供完整的四格內容；需要主體、行動及另外兩個新聞片段。")
    ids = [f.get("id") for f in fields]
    if all(name is None for name in ids):
        for name, field in zip(FIELD_IDS, fields):
            field["id"] = name
        repairs.append("四格未標記內部編號，已依約定的輸出順序補上。")
    elif not all(isinstance(name, str) for name in ids) or set(ids) != set(FIELD_IDS):
        raise ValueError("模型的四格編號缺漏或重複，無法可靠對應答案；請重新生成。")
    elif ids != FIELD_IDS:
        lookup = {f["id"]: f for f in fields}
        fields = [lookup[name] for name in FIELD_IDS]
        repairs.append("已依欄位編號重新排列四格，保留各格原本內容。")
    return fields


def normalize_connectors(value, repairs):
    original = copy.deepcopy(value)
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            pass
    if isinstance(value, list) and len(value) == 3 and all(c is None or isinstance(c, str) and len(c.strip()) <= 30 for c in value):
        result = [c.strip() if isinstance(c, str) else "" for c in value]
        if result != original:
            repairs.append("已整理連接詞格式（將文字列表解開、null 轉成空字串或去除多餘空白）。")
        return result
    repairs.append("連接詞缺漏或格式不符，已改用三個逗號串接；四格答案不變，未加入因果關係。")
    return ["，", "，", "，"]


def clean_plan(raw, repairs):
    """只保留公開出題資料，不帶入模型任意增加的推理欄位。"""
    if not isinstance(raw, dict):
        raise ValueError("規劃不是 JSON 物件。")
    raw = copy.deepcopy(raw)
    if isinstance(raw.get("plan"), dict) and "fields" not in raw and "suitable" not in raw:
        raw = raw["plan"]
        repairs.append("已取出 plan 包裝中的出題資料。")
    plan = {k: raw[k] for k in ("suitable", "selected_index", "template_id", "reason", "connectors", "evidence_quotes") if k in raw}
    if isinstance(plan.get("suitable"), str) and plan["suitable"].strip().lower() in ("true", "false"):
        plan["suitable"] = plan["suitable"].strip().lower() == "true"
        repairs.append("已將是否適合出題的文字值轉成布林值。")
    index = plan.get("selected_index")
    if isinstance(index, str) and re.fullmatch(r"\d{1,3}", index.strip()):
        plan["selected_index"] = int(index)
        repairs.append("已將新聞編號由文字轉成整數，仍使用從 0 開始的編號。")
    assessment = raw.get("assessment")
    plan["assessment"] = [{k: f[k] for k in ("index", "note") if k in f}
                          for f in assessment if isinstance(f, dict)][:8] if isinstance(assessment, list) else []
    # 不適合出題時可以沒有 fields，仍保留拒絕理由。
    fields = ordered_fields(raw.get("fields"), repairs) if plan.get("suitable") is True else []
    plan["fields"] = [{k: f[k] for k in ("id", "answer", "level", "dictionary_id", "mapping_note") if k in f} for f in fields]
    return plan
