"""歷史與 AI 題目共用同一組四欄 UI；所有遊戲狀態以 gr.State 隔離。"""
import copy
import html
import json

import gradio as gr

from .game import field_labels, new_round, sentence, submit
from .generation import generate_question, GenerationError
from .news import fetch_news
from .providers import ProviderError
from .storage import read_json
from .diagnostics import format_report


def cards(q):
    return [f'<h4>{html.escape(field_labels(q)[i])}</h4><div class="emoji-card" aria-label="{html.escape(field_labels(q)[i])}的謎面">{html.escape(f["emoji"])}</div>' for i, f in enumerate(q["fields"])]


def board_values(state):
    q = state["question"]
    return [state, q["title"], *cards(q), *[gr.update(choices=f["options"], value=None, interactive=True, label=field_labels(q)[i]) for i, f in enumerate(q["fields"])],
            sentence(q, [None] * 4), "尚未使用提示。", "", "", gr.update(interactive=True), gr.update(interactive=True),
            gr.update(visible=False, open=False)]


def reveal_text(state):
    q, result = state["question"], state["result"]
    lines = [f"答對 {sum(result['correct'])}/4 欄｜得分 {result['score']}/100｜提示 {state['hints_used']} 次",
             "你的拼句：" + sentence(q, result["choices"]),
             "正確拼句：" + sentence(q, [f["answer"] for f in q["fields"]])]
    for label, field, correct in zip(field_labels(q), q["fields"], result["correct"]):
        lines.append(f"{'✓' if correct else '✗'} {label}：{field['answer']}\n{field['emoji']} → {field['explanation']}")
    lines += [q["background"], "來源：" + q["source"]["title"], "日期：" + q["source"].get("date", "未提供"), q["source"].get("url", "使用者提供文字，未提供連結")]
    return "\n\n".join(lines)


CSS = """
.emoji-card {font-size:clamp(30px,4vw,52px);text-align:center;padding:24px 8px;
border:1px solid #b7d7ce;border-radius:16px;background:#f0faf6;color:#173d32;min-height:115px;
display:flex;align-items:center;justify-content:center;word-break:break-word;}
"""


def build_app():
    settings = read_json("data/settings.json")
    history = sorted(read_json("data/history.json"), key=lambda q: q["date"])
    initial = new_round(history[0])
    with gr.Blocks(title="猜市場｜Emoji 事件拼句") as demo:
        gr.Markdown("# 🧩 猜市場 · 回顧 2026\n沿著月份回看這一年的科技與市場事件，再讓 AI 把今日新聞變成四格謎題。年度關卡免 key；AI 時事使用自己的 Groq 或 Gemini key。")
        with gr.Accordion("玩法與符號規則", open=False):
            gr.Markdown("每格選一個答案，四格選好後送出。每欄 25 分，每次提示扣 10 分，最低 0 分。送出後揭曉並鎖定，重玩不覆蓋首次成績。\n\n四格名稱會隨題型改變：市場變動、產品發布、投資建設或事件動態；不必每題都猜股價。符號可以是**諧音、拆字、品牌顏色、首字母或產業示意**。例如 🟨🧑🎖️ 可以拆讀黃仁勳；🏭💾 可只表示某半導體公司。允許 N、AI 等少量字母，字典是一種參考讀法，不是唯一答案。\n\nAI 題屬實驗性內容，結構檢查不能保證語意正確。引用疑點會標為待人工核對，不因標點或同義改寫直接拒絕。")
        state = gr.State(initial)
        scores = gr.State({})
        news_state = gr.State([])
        with gr.Tabs():
            with gr.Tab("回顧 2026"):
                gr.Markdown(f"**{len(history)} 個月份事件，依發生日排序。** 財報題以公告日編排，不把財報涵蓋期間誤當發布日期。")
                historical = gr.Dropdown(choices=[(q["title"], i) for i, q in enumerate(history)], value=0, label="選擇關卡")
                with gr.Row():
                    load = gr.Button("載入／重玩這一關", variant="primary")
                    next_history = gr.Button("前往下一個月份 →")
            with gr.Tab("AI 時事實驗"):
                gr.Markdown(f"先取得新聞，再由 AI 從最多 {settings.get('candidate_limit', 5)} 則中選一則；也可指定或自行補充素材。標題足夠就能出題，不強求市場影響。正常兩次模型呼叫，不自動重試；出題後清空 key 輸入欄。")
                with gr.Row():
                    provider = gr.Dropdown(choices=list(settings["models"]), value="Groq", label="供應商")
                    model = gr.Textbox(value=settings["models"]["Groq"], label="模型名稱（可改）")
                    key = gr.Textbox(type="password", label="自己的 API key", html_attributes={"autocomplete": "off"})
                mode = gr.Radio(["AI 從候選新聞選題", "使用貼上的素材"], value="AI 從候選新聞選題", label="素材方式")
                fetch = gr.Button("1. 取得近期新聞（不用 AI）")
                with gr.Accordion("素材工作台（展開會看到題材，適合出題者或測試）", open=False):
                    news_choice = gr.Dropdown(choices=[], label="指定一則新聞（清空則由 AI 選題）", value=None)
                    news_preview = gr.Textbox(label="RSS 實際取得的文字（不是全文）", lines=6, interactive=False)
                    copy_news = gr.Button("把選定新聞複製到下方，供我補充或改寫")
                    title = gr.Textbox(label="貼上新聞標題", max_length=500)
                    summary = gr.Textbox(label="補充摘要（選填；可補地點、時間、特色，不必有股價結果）", lines=4, max_length=4000)
                    url = gr.Textbox(label="原文網址（選填；不會下載該網址）")
                    date = gr.Textbox(label="新聞日期（選填）", max_length=30)
                generate = gr.Button("2. 生成並載入 AI 題", variant="primary")
                with gr.Accordion("出題診斷／人工調整（失敗時展開，可能包含答案）", open=False):
                    diagnostics = gr.Textbox(label="發生什麼事、目前進度與下一步", lines=10, interactive=False)
                    with gr.Accordion("技術資料 JSON（除錯用，可略過）", open=False):
                        technical_json = gr.Textbox(label="完整診斷資料（已排除 API key）", lines=8, interactive=False)
        status = gr.Textbox(value="已載入歷史關卡 01，直接往下作答即可。", label="狀態", interactive=False)
        current_title = gr.Textbox(value=initial["question"]["title"], label="目前題目", interactive=False)
        gr.Markdown("## 四格謎面\n由左至右解讀；文字選項會在下方即時拼成完整句子。")
        symbols, choices = [], []
        with gr.Row():
            for i, field in enumerate(initial["question"]["fields"]):
                with gr.Column(min_width=170):
                    symbols.append(gr.HTML(cards(initial["question"])[i]))
                    choices.append(gr.Dropdown(choices=field["options"], label=field_labels(initial["question"])[i], value=None))
        preview = gr.Textbox(value=sentence(initial["question"], [None] * 4), label="你的事件拼句", interactive=False)
        with gr.Row():
            hint_button = gr.Button("給我一個提示（−10 分）")
            submit_button = gr.Button("送出完整句子", variant="primary")
        hints = gr.Textbox(value="尚未使用提示。", label="提示", interactive=False)
        result = gr.Textbox(label="結果與解析", lines=12, interactive=False)
        with gr.Accordion("AI 出題對照", open=False, visible=False) as trace_panel:
            trace = gr.Textbox(label="檢索詞條與可核對的規劃摘要", lines=10, interactive=False)
        score_view = gr.Textbox(label="本次工作階段首次成績", value="尚未作答。", interactive=False)
        board_outputs = [state, current_title, *symbols, *choices, preview, hints, result, trace, submit_button, hint_button, trace_panel]

        def change_preview(s, *answers):
            return sentence(s["question"], answers)

        for choice in choices:
            choice.change(change_preview, [state, *choices], preview, queue=False, api_visibility="private")

        def load_history(index):
            return [*board_values(new_round(history[int(index)])), "已載入歷史關卡；重新作答不覆蓋首次成績。"]

        load.click(load_history, historical, [*board_outputs, status], api_visibility="private", concurrency_id="game")

        def advance_history(index):
            next_index = (int(index) + 1) % len(history)
            return [next_index, *load_history(next_index)]

        next_history.click(advance_history, historical, [historical, *board_outputs, status], api_visibility="private", concurrency_id="game")
        provider.change(lambda p: settings["models"][p], provider, model, queue=False, api_visibility="private")

        def get_news():
            items, failures = fetch_news()
            message = f"取得 {len(items)} 則近 {settings['news_max_age_days']} 天新聞。"
            if failures or not items:
                message += " 部分來源無法讀取或沒有可用資料，可改用貼上素材。"
            return items, gr.update(choices=[(x["title"], i) for i, x in enumerate(items)], value=None), message

        fetch.click(get_news, None, [news_state, news_choice, status], api_visibility="private", concurrency_id="game")

        def inspect_news(items, index):
            if not items:
                return "尚未取得新聞。"
            selected = items[:settings.get("candidate_limit", 5)] if index is None or not 0 <= int(index) < len(items) else [items[int(index)]]
            return "\n\n".join(f"{a['date']}｜{a['title']}\n摘要：{a.get('summary') or '（沒有摘要）'}\n{a.get('url', '')}" for a in selected)

        news_choice.change(inspect_news, [news_state, news_choice], news_preview, queue=False, api_visibility="private")
        news_state.change(inspect_news, [news_state, news_choice], news_preview, queue=False, api_visibility="private")

        def copy_selected(items, index):
            if not items:
                return [gr.skip()] * 5
            a = items[0 if index is None or not 0 <= int(index) < len(items) else int(index)]
            return "使用貼上的素材", a["title"], a.get("summary", ""), a.get("url", ""), a.get("date", "")

        copy_news.click(copy_selected, [news_state, news_choice], [mode, title, summary, url, date], api_visibility="private", concurrency_id="game")

        def make_ai(p, k, m, source_mode, items, index, t, text, link, day):
            # 失敗時保留既有題目，不讓未通過檢查的內容進入遊戲。
            try:
                if source_mode == "使用貼上的素材":
                    article = {"title": t.strip(), "summary": text.strip(), "url": link.strip(), "date": day.strip()}
                else:
                    if not items:
                        raise ValueError("請先取得新聞，或切換為貼上素材。")
                    article = items[:settings.get("candidate_limit", 5)] if index is None else items[int(index)]
                q = generate_question(article, p, k, m.strip())
                warnings = q["trace"].get("warnings", [])
                repairs = q["trace"].get("repairs", [])
                message = "已載入 AI 題；選好四欄後送出。"
                if repairs:
                    message += f" 已自動整理 {len(repairs)} 處回覆格式，沒有額外呼叫 AI。"
                message += " 注意：" + "；".join(warnings) if warnings else ""
                return [*board_values(new_round(q)), message, "", "出題成功。選題與自動整理說明將於作答後顯示，避免提前洩題。", ""]
            except GenerationError as exc:
                details = json.dumps({"message": str(exc), **exc.diagnostics}, ensure_ascii=False, indent=2)
                return [*[gr.skip() for _ in board_outputs], str(exc), "", format_report(exc.diagnostics, str(exc)), details]
            except (ValueError, ProviderError) as exc:
                return [*[gr.skip() for _ in board_outputs], str(exc), "", format_report({"stage": "輸入檢查"}, str(exc)), ""]
            except Exception:
                return [*[gr.skip() for _ in board_outputs], "出題未完成；舊題已保留，未自動重試。請確認素材與模型設定。", "", "未預期錯誤；未顯示可能含敏感資料的原始例外。", ""]

        generate.click(make_ai, [provider, key, model, mode, news_state, news_choice, title, summary, url, date],
                       [*board_outputs, status, key, diagnostics, technical_json], api_visibility="private", concurrency_id="game", concurrency_limit=1, trigger_mode="once")

        def hint(s):
            s = copy.deepcopy(s)
            if not s["submitted"]:
                s["hints_used"] = min(s["hints_used"] + 1, len(s["question"]["hints"]))
            text = "\n".join(s["question"]["hints"][:s["hints_used"]]) or "尚未使用提示。"
            return s, text, gr.update(interactive=not s["submitted"] and s["hints_used"] < len(s["question"]["hints"]))

        hint_button.click(hint, state, [state, hints, hint_button], api_visibility="private", concurrency_id="game")

        def answer(s, records, *answers):
            try:
                updated = submit(s, answers)
            except ValueError as exc:
                return [s, records, gr.skip(), gr.skip(), gr.skip(), *[gr.skip() for _ in choices], gr.skip(), gr.skip(), gr.skip(), str(exc)]
            q = updated["question"]
            records = dict(records)
            records.setdefault(q["id"], {"title": q["title"], "score": updated["result"]["score"]})
            record_text = "\n".join(f"{r['title']}：{r['score']}/100" for r in records.values())
            has_trace = bool(q.get("trace"))
            details = format_report({"stage": "完成", **q["trace"]}) if has_trace else ""
            return [updated, records, reveal_text(updated), details, record_text,
                    *[gr.update(interactive=False) for _ in choices], gr.update(interactive=False), gr.update(interactive=False),
                    gr.update(visible=has_trace, open=False), "已揭曉。可載入歷史題重玩，或生成下一題。"]

        submit_button.click(answer, [state, scores, *choices], [state, scores, result, trace, score_view, *choices, submit_button, hint_button, trace_panel, status],
                            api_visibility="private", concurrency_id="game", trigger_mode="once")
    return demo
