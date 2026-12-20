"""將出題診斷轉成玩家／出題者可讀的摘要，不直接傾倒候選新聞 JSON。"""


def short(value, limit=240):
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit] + "…"


def format_report(data, message=""):
    stage = data.get("stage", "尚未開始")
    lines = ["出題完成。" if stage == "完成" else "本次未載入新題；原本的題目已保留。", f"進度：{stage}"]
    if message:
        lines.append("原因：" + short(message, 400))
    if data.get("provider"):
        lines.append(f"模型：{data['provider']} / {data.get('model', '')}")
    candidates = data.get("candidates", [])
    if candidates:
        lines.append(f"檢視素材：{len(candidates)} 則")
    index = data.get("selected_index")
    if type(index) is int and 0 <= index < len(candidates):
        chosen = candidates[index]
        lines.append(f"選中新聞：第 {index + 1} 則，{short(chosen.get('title'))}")
    plan = data.get("plan") or {}
    if plan.get("reason"):
        lines.append("選題說明：" + short(plan["reason"]))
    for heading, key in (("已自動整理（未增加模型呼叫）", "repairs"), ("需要人工留意", "warnings")):
        notes = data.get(key) or []
        if notes:
            lines.append("\n" + heading + "：")
            lines.extend("• " + short(note) for note in notes[:8])
    fields = plan.get("fields") or []
    if fields:
        labels = plan.get("labels") or ["第 1 格", "第 2 格", "第 3 格", "第 4 格"]
        lines.append("\n四格規劃（會透露答案）：")
        for i, field in enumerate(fields[:4]):
            lines.append(f"{labels[i]}：{short(field.get('answer'), 100)}")
            if field.get("mapping_note"):
                lines.append("  符號構想：" + short(field["mapping_note"], 120))
    notes = plan.get("assessment") or []
    if notes and not fields:
        lines.append("\n候選新聞評估：")
        for item in notes[:5]:
            number = item.get("index")
            prefix = f"第 {number + 1} 則" if type(number) is int else "候選"
            lines.append(prefix + "：" + short(item.get("note")))
    quotes = plan.get("evidence_quotes") or []
    if quotes:
        lines.append("\n來源摘句（請配合警告判讀）：")
        lines.extend("• " + short(q, 180) for q in quotes[:4])
    if stage != "完成":
        if stage in ("規劃格式檢查", "遊戲格式檢查"):
            advice = "這是模型回覆的內容／格式問題，不表示 API key 無效。可再次生成，或到素材工作台改選／補充新聞；需要回報時附上本摘要即可。"
        elif "HTTP" in message or "逾時" in message or "JSON" in message:
            advice = "先依原因確認模型、額度或連線；回覆若未完成，可手動再試。程式沒有自動重試。"
        else:
            advice = "到素材工作台指定或補充新聞後再生成。若缺少 key，先輸入所選供應商的 key。"
        lines.append("\n下一步：" + advice)
    return "\n".join(lines)
