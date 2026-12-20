"""一次選題與規劃、一次生成符號；固定遊戲資料由程式組裝。"""
import copy
import re
import unicodedata
import uuid

from .game import FIELD_IDS, require_text, safe_url, validate_question
from .providers import call_json, ProviderError
from .retrieval import retrieve
from .storage import read_json, read_prompt
from .model_format import clean_plan, normalize_connectors, ordered_fields


class GenerationError(ValueError):
    def __init__(self, stage, message, diagnostics):
        super().__init__(f"{stage}：{message}")
        self.stage = stage
        self.diagnostics = diagnostics


def scrub(value, key):
    """診斷只保存公開規劃欄位，並移除可能回顯的本次 key。"""
    if isinstance(value, str):
        return value.replace(key.strip(), "[已移除敏感內容]") if key and key.strip() else value
    if isinstance(value, list):
        return [scrub(x, key) for x in value]
    if isinstance(value, dict):
        return {str(k): scrub(v, key) for k, v in value.items()}
    return value


def normalized(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text)).casefold()


def public_plan(raw, repairs=None):
    """不保留任意模型額外欄位（例如 reasoning / thought）。"""
    return clean_plan(raw, repairs if repairs is not None else [])


def validate_plan(plan, article, entries, repairs=None):
    """格式錯誤阻擋；字典與引用疑點轉成可見警告，不要求逐字對應。"""
    templates = {t["id"]: t for t in read_json("data/question_templates.json")}
    if plan.get("template_id") not in templates:
        raise ValueError("規劃未選擇支援的四格句型。")
    fields = plan.get("fields", [])
    if [f.get("id") for f in fields] != FIELD_IDS:
        raise ValueError("規劃需要依序提供四個欄位。")
    plan["connectors"] = normalize_connectors(plan.get("connectors"), repairs if repairs is not None else [])
    plan["labels"] = templates[plan["template_id"]]["labels"]
    warnings = []
    lookup = {e["id"]: e for e in entries}
    for i, field in enumerate(fields):
        require_text(field.get("answer"), "規劃答案", 100)
        expected = ("entity", "category") if i == 0 else (FIELD_IDS[i],)
        if field.get("level") not in expected:
            raise ValueError("規劃欄位層級格式錯誤。")
        entry_id = field.get("dictionary_id", "")
        if entry_id and entry_id not in lookup:
            warnings.append(f"{plan['labels'][i]}使用未收錄的字典 id；已改為自由對照。")
            field["dictionary_id"] = ""
        elif i == 0 and entry_id and lookup[entry_id]["level"] != field["level"]:
            warnings.append("主體的參考詞條與答案層級不同；不強制套用該詞條，請檢視符號解析。")
            field["dictionary_id"] = ""
    quotes = plan.get("evidence_quotes", [])
    source = normalized(article["title"] + " " + article.get("summary", ""))
    if not isinstance(quotes, list) or not quotes:
        warnings.append("模型未附來源摘句；題目仍生成，請對照原新聞檢查。")
        plan["evidence_quotes"] = []
    else:
        plan["evidence_quotes"] = [q[:1000] for q in quotes[:4] if isinstance(q, str)]
        if not plan["evidence_quotes"] or any(not normalized(q) or normalized(q) not in source for q in plan["evidence_quotes"]):
            warnings.append("部分來源摘句無法在輸入文字中找到（已忽略空白與標點差異）；請人工核對，不能視為已查證。")
    return plan, warnings


def assemble_question(plan, written, article, repairs=None):
    repairs = repairs if repairs is not None else []
    outputs = ordered_fields(written.get("fields"), repairs)
    fields = []
    for planned, output in zip(plan["fields"], outputs):
        answer = planned["answer"]
        alternatives = output.get("distractors")
        if alternatives is None:
            alternatives = output.get("options", [])
        if not isinstance(alternatives, list):
            raise ValueError("干擾選項格式錯誤。")
        distractors = []
        for option in alternatives:
            if isinstance(option, str) and option.strip() and option.strip() != answer and option.strip() not in distractors:
                distractors.append(option.strip())
        if len(distractors) < 2:
            label = plan["labels"][len(fields)]
            raise ValueError(f"「{label}」只有 {len(distractors)} 個有效干擾選項，至少需要 2 個。程式不會自行編造選項，請重新生成。")
        fields.append({"id": planned["id"], "answer": answer, "level": planned["level"],
                       "emoji": output.get("emoji"), "explanation": output.get("explanation"),
                       "options": [answer, *distractors[:3]]})
    q = {"id": "ai-" + uuid.uuid4().hex, "title": "AI 時事實驗題", "date": article.get("date", ""),
         "template_id": plan["template_id"], "labels": plan["labels"], "connectors": plan["connectors"],
         "fields": fields, "hints": written.get("hints"), "background": written.get("background"),
         "source": {"title": article["title"], "url": article.get("url", ""), "date": article.get("date", "")}}
    return validate_question(q)


def generate_question(articles, provider, key, model):
    """接受一則 dict 或一批新聞；只進行一次 Planner 與一次 Writer 呼叫。"""
    settings = read_json("data/settings.json")
    diagnostics = {"stage": "輸入檢查", "candidates": [], "warnings": [], "repairs": [], "provider": provider, "model": model}
    stage = "輸入檢查"
    try:
        if not key or not key.strip():
            raise ValueError("請先提供所選供應商的 API key；尚未呼叫模型。")
        articles = [articles] if isinstance(articles, dict) else articles
        if not isinstance(articles, list) or not articles:
            raise ValueError("請取得新聞，或提供一則標題。")
        candidates, entry_map = [], {}
        for article in articles[:settings.get("candidate_limit", 5)]:
            require_text(article.get("title"), "新聞標題", 500)
            summary = article.get("summary") or ""
            if not isinstance(summary, str) or len(summary) > 4000:
                raise ValueError("摘要須為 4000 字內文字，可留白。")
            if article.get("url") and not safe_url(article["url"]):
                raise ValueError("來源網址須為 http(s)，或留白。")
            clean = {"title": article["title"].strip(), "summary": summary.strip(), "url": article.get("url", ""), "date": article.get("date", "")}
            candidates.append(clean)
            for entry in retrieve(clean["title"] + " " + clean["summary"]):
                entry_map[entry["id"]] = entry
        diagnostics["candidates"] = copy.deepcopy(candidates)
        entries = list(entry_map.values())
        stage = "選題與規劃"
        raw = call_json(provider, key, model, read_prompt("planner.txt"),
                        {"candidates": [{"index": i, **a} for i, a in enumerate(candidates)],
                         "dictionary": entries, "templates": read_json("data/question_templates.json")}, settings["timeout_seconds"])
        stage = "規劃格式檢查"
        plan = public_plan(raw, diagnostics["repairs"])
        diagnostics["plan"] = copy.deepcopy(plan)
        if plan.get("suitable") is not True:
            stage = "選題與規劃"
            reason = plan.get("reason")
            message = reason[:1500] if isinstance(reason, str) and reason.strip() else "候選新聞都缺少足以拆成四格的資訊；請在素材工作台補充背景或換一批。"
            raise ValueError(message)
        index = plan.get("selected_index", 0 if len(candidates) == 1 else None)
        if type(index) is not int or not 0 <= index < len(candidates):
            raise ValueError("模型選取的新聞編號不存在。")
        article = candidates[index]
        diagnostics["selected_index"] = index
        stage = "規劃格式檢查"
        plan, warnings = validate_plan(plan, article, entries, diagnostics["repairs"])
        diagnostics.update(plan=copy.deepcopy(plan), warnings=warnings)
        stage = "符號與選項生成"
        written = call_json(provider, key, model, read_prompt("writer.txt"), {"news": article, "plan": plan, "dictionary": entries}, settings["timeout_seconds"])
        diagnostics["draft"] = {
            "fields": [{k: f[k] for k in ("id", "emoji", "distractors", "options", "explanation") if k in f}
                       for f in (written.get("fields") or []) if isinstance(f, dict)],
            "hints": written.get("hints"), "background": written.get("background")}
        stage = "遊戲格式檢查"
        q = assemble_question(plan, written, article, diagnostics["repairs"])
        diagnostics["stage"] = "完成"
        q["trace"] = scrub({**diagnostics, "provider": provider, "model": model,
                             "retrieved_ids": list(entry_map)}, key)
        return scrub(q, key)
    except (ValueError, ProviderError) as exc:
        diagnostics["stage"] = stage
        raise GenerationError(stage, scrub(str(exc), key), scrub(diagnostics, key)) from None
    except (TypeError, KeyError, AttributeError):
        diagnostics["stage"] = stage
        raise GenerationError(stage, "模型回傳的資料型別不符，既有題目已保留；可查看診斷後調整提示或素材。", scrub(diagnostics, key)) from None
