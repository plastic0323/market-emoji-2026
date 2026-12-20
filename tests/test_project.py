import copy
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from market_emoji.game import new_round, sentence, submit, validate_question, field_labels
from market_emoji.generation import generate_question, validate_plan, GenerationError
from market_emoji.news import parse_feed
from market_emoji.providers import ProviderError, call_json
from market_emoji.retrieval import retrieve, matches
from market_emoji.storage import ROOT, read_json


class GameTests(unittest.TestCase):
    def setUp(self):
        self.q = read_json("tests/fixtures/split_event.json")[0]

    def test_history_and_scoring(self):
        state = new_round(self.q)
        state["hints_used"] = 2
        answers = [f["answer"] for f in self.q["fields"]]
        result = submit(state, answers)
        self.assertEqual(result["result"]["score"], 80)
        self.assertFalse(state["submitted"])
        self.assertEqual(submit(result, [None] * 4), result)
        self.assertIn("一股拆成十股", sentence(self.q, answers))

    def test_partial_and_incomplete(self):
        answers = [f["answer"] for f in self.q["fields"]]
        answers[0] = next(x for x in self.q["fields"][0]["options"] if x != answers[0])
        self.assertEqual(submit(new_round(self.q), answers)["result"]["score"], 75)
        with self.assertRaises(ValueError):
            submit(new_round(self.q), [None] * 4)

    def test_reject_duplicate_missing_answer_and_text_emoji(self):
        for change in ("duplicate", "missing", "text"):
            q = copy.deepcopy(self.q)
            if change == "duplicate":
                q["fields"][0]["options"][1] = q["fields"][0]["options"][0]
            elif change == "missing":
                q["fields"][0]["answer"] = "不存在"
            else:
                q["fields"][0]["emoji"] = "輝達📈"
            with self.assertRaises(ValueError):
                validate_question(q)

    def test_sessions_do_not_share_state(self):
        one, two = new_round(self.q), new_round(self.q)
        one["question"]["fields"][0]["options"].clear()
        self.assertEqual(len(two["question"]["fields"][0]["options"]), 4)

    def test_2026_twelve_months_and_sources(self):
        questions = read_json("data/history.json")
        self.assertEqual(len(questions), 12)
        self.assertEqual([q["date"][5:7] for q in questions], [f"{m:02d}" for m in range(1, 13)])
        self.assertEqual(len({q["id"] for q in questions}), 12)
        for q in questions:
            validate_question(q)
            self.assertTrue(q["date"].startswith("2026-"))
            self.assertTrue(q["source"]["url"].startswith("https://"))
            result = submit(new_round(q), [f["answer"] for f in q["fields"]])
            self.assertEqual(result["result"]["score"], 100)

    def test_letters_and_numbers_with_emoji_but_not_plain_answer(self):
        for allowed in ("🟩⬛N", "💾G6", "📱1️⃣1️⃣", "🤖AI", "🛒A→Z"):
            q = copy.deepcopy(self.q)
            q["fields"][0]["emoji"] = allowed
            validate_question(q)
        for rejected in ("NVIDIA", "🤖NVIDIA", "AI", "輝達📈"):
            q["fields"][0]["emoji"] = rejected
            with self.assertRaises(ValueError):
                validate_question(q)


class RetrievalTests(unittest.TestCase):
    def test_entity_and_fallback(self):
        ids = [e["id"] for e in retrieve("NVIDIA 發表新 GPU，營收成長")]
        self.assertIn("nvidia", ids)
        self.assertIn("semiconductor", ids)
        self.assertIn("revenue", ids)

    def test_unknown_restaurant_uses_category(self):
        entries = retrieve("小鹿餐飲公司發布營收")
        self.assertIn("restaurant", [e["id"] for e in entries])
        self.assertNotIn("nvidia", [e["id"] for e in entries])

    def test_ascii_alias_word_boundary(self):
        self.assertFalse(matches("chair manufacturing", "AI"))
        self.assertTrue(matches("AI 晶片", "AI"))
        self.assertTrue(matches("AI晶片與NVIDIA合作", "AI"))
        self.assertTrue(matches("NVIDIA發表新品", "NVIDIA"))


class ProviderTests(unittest.TestCase):
    @patch("market_emoji.providers.requests.post")
    def test_groq_contract(self, post):
        post.return_value = Mock(ok=True)
        post.return_value.json.return_value = {"choices": [{"message": {"content": '{"ok":true}'}}]}
        self.assertEqual(call_json("Groq", "test-secret", "openai/gpt-oss-120b", "JSON", {}), {"ok": True})
        kwargs = post.call_args.kwargs
        self.assertEqual(kwargs["json"]["response_format"], {"type": "json_object"})
        self.assertNotIn("test-secret", post.call_args.args[0])

    @patch("market_emoji.providers.requests.post")
    def test_gemini_contract(self, post):
        post.return_value = Mock(ok=True)
        post.return_value.json.return_value = {"candidates": [{"content": {"parts": [{"thought": True, "text": "hidden"}, {"text": '{"ok":true}'}]}}]}
        self.assertEqual(call_json("Gemini", "test-secret", "gemini-3.5-flash-lite", "JSON", {}), {"ok": True})
        self.assertEqual(post.call_args.kwargs["headers"], {"x-goog-api-key": "test-secret"})

    @patch("market_emoji.providers.requests.post")
    def test_errors_do_not_echo_provider_body(self, post):
        post.return_value = Mock(ok=False, status_code=401, text="test-secret")
        with self.assertRaises(ProviderError) as ctx:
            call_json("Groq", "test-secret", "model", "JSON", {})
        self.assertNotIn("test-secret", str(ctx.exception))
        self.assertEqual(post.call_count, 1)

    @patch("market_emoji.providers.requests.post")
    def test_no_key_no_call(self, post):
        with self.assertRaises(ProviderError):
            call_json("Groq", "", "model", "JSON", {})
        post.assert_not_called()


class GenerationTests(unittest.TestCase):
    def fixture(self):
        q = read_json("tests/fixtures/split_event.json")[0]
        article = {"title": "輝達宣布股票分割", "summary": "輝達將一股拆成十股，股東持有的股數變成原來的十倍。", "url": q["source"]["url"], "date": "2024-05-22"}
        plan = {"suitable": True, "selected_index": 0, "template_id": "market", "fields": [], "connectors": q["connectors"], "evidence_quotes": [article["summary"]]}
        for f, evidence in zip(q["fields"], ["輝達", "一股拆成十股", "股東持有的股數", "原來的十倍"]):
            plan["fields"].append({"id": f["id"], "answer": f["answer"], "level": f["level"], "dictionary_id": "nvidia" if f["id"] == "subject" else "", "evidence": evidence})
        return q, article, plan

    @patch("market_emoji.generation.call_json")
    def test_shared_game_receives_ai_question(self, call):
        q, article, plan = self.fixture()
        call.side_effect = [plan, q]
        generated = generate_question(article, "Groq", "test-secret", "model")
        result = submit(new_round(generated), [f["answer"] for f in generated["fields"]])
        self.assertEqual(result["result"]["score"], 100)
        self.assertEqual(call.call_count, 2)
        self.assertNotIn("test-secret", json.dumps(generated))

    @patch("market_emoji.generation.call_json")
    def test_insufficient_news_stops_after_planner(self, call):
        _, article, _ = self.fixture()
        call.return_value = {"suitable": False, "reason": "不足"}
        with self.assertRaises(ValueError):
            generate_question(article, "Gemini", "key", "model")
        self.assertEqual(call.call_count, 1)

    def test_unmatched_evidence_becomes_warning(self):
        _, article, plan = self.fixture()
        plan["evidence_quotes"] = ["股價漲停"]
        _, warnings = validate_plan(plan, article, retrieve(article["title"]))
        self.assertTrue(warnings)
        self.assertIn("人工核對", warnings[0])

    @patch("market_emoji.generation.call_json")
    def test_writer_answer_and_connectors_ignored(self, call):
        q, article, plan = self.fixture()
        q["fields"][3]["answer"] = "原來的十分之一"
        call.side_effect = [plan, q]
        q["connectors"] = ["錯誤", "錯誤", "錯誤"]
        output = generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual(output["fields"][3]["answer"], plan["fields"][3]["answer"])
        self.assertEqual(output["connectors"], plan["connectors"])

    @patch("market_emoji.generation.call_json")
    def test_title_only_investment_and_free_mapping(self, call):
        article = {"title": "某科技公司計畫在高雄設立研發中心", "summary": ""}
        plan = {"suitable": True, "template_id": "investment", "selected_index": 0,
                "connectors": ["", "", "，地點在"], "evidence_quotes": [article["title"]],
                "fields": [{"id": name, "level": "category" if i == 0 else name, "answer": answer, "dictionary_id": ""}
                           for i, (name, answer) in enumerate(zip(["subject", "event", "target", "result"], ["某科技公司", "計畫設立", "研發中心", "高雄"]))]}
        written = {"fields": [{"id": field["id"], "emoji": symbols, "explanation": "符號聯想", "distractors": options}
                              for field, symbols, options in zip(plan["fields"], ["🏢💻", "🏗️📅", "🔬🏢", "⬆️🐻"],
                              [["某餐飲公司", "某航運公司"], ["宣布關閉", "決定出售"], ["物流倉庫", "觀光飯店"], ["台北", "台中"]])],
                   "hints": ["這是設立計畫。"], "background": article["title"]}
        call.side_effect = [plan, written]
        q = generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual(field_labels(q)[3], "規模或地點")
        self.assertEqual(q["fields"][3]["emoji"], "⬆️🐻")
        self.assertIn("高雄", sentence(q, [f["answer"] for f in q["fields"]]))
        self.assertEqual(call.call_count, 2)

    @patch("market_emoji.generation.call_json")
    def test_select_second_candidate_in_one_call(self, call):
        q, article, plan = self.fixture()
        plan["selected_index"] = 1
        call.side_effect = [plan, q]
        output = generate_question([{"title": "今日焦點", "summary": ""}, article], "Gemini", "test-secret", "model")
        self.assertEqual(output["source"]["title"], article["title"])
        self.assertEqual(output["trace"]["selected_index"], 1)
        self.assertEqual(len(call.call_args_list[0].args[4]["candidates"]), 2)
        self.assertEqual(call.call_count, 2)

    @patch("market_emoji.generation.call_json")
    def test_reason_and_diagnostics_without_key_or_thought(self, call):
        _, article, _ = self.fixture()
        call.return_value = {"suitable": False, "reason": "缺少地點 test-secret", "thought": "NEVER EXPOSE THIS",
                             "assessment": [{"index": 0, "note": "只有公司名稱"}]}
        with self.assertRaises(GenerationError) as ctx:
            generate_question(article, "Groq", "test-secret", "model")
        report = str(ctx.exception) + json.dumps(ctx.exception.diagnostics)
        self.assertIn("缺少地點", str(ctx.exception))
        self.assertNotIn("test-secret", report)
        self.assertNotIn("NEVER EXPOSE", report)
        self.assertEqual(ctx.exception.stage, "選題與規劃")
        self.assertEqual(call.call_count, 1)

    @patch("market_emoji.generation.call_json")
    def test_invalid_index_rejected(self, call):
        _, article, plan = self.fixture()
        plan["selected_index"] = 99
        call.return_value = plan
        with self.assertRaises(GenerationError):
            generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual(call.call_count, 1)

    def test_evidence_punctuation_and_unknown_dictionary(self):
        _, article, plan = self.fixture()
        plan["evidence_quotes"] = [article["summary"].replace("，", " ").replace("。", "")]
        _, warnings = validate_plan(plan, article, retrieve(article["title"]))
        self.assertEqual(warnings, [])
        plan["fields"][0]["dictionary_id"] = "unknown"
        result, warnings = validate_plan(plan, article, [])
        self.assertTrue(warnings)
        self.assertEqual(result["fields"][0]["dictionary_id"], "")

    @patch("market_emoji.generation.call_json")
    def test_writer_can_rearrange_dictionary_symbols(self, call):
        q, article, plan = self.fixture()
        q["fields"][0]["emoji"] = "N🟩⬛"
        call.side_effect = [plan, q]
        self.assertEqual(generate_question(article, "Groq", "test-secret", "model")["fields"][0]["emoji"], "N🟩⬛")

    @patch("market_emoji.generation.call_json")
    def test_bad_writer_retains_public_draft(self, call):
        q, article, plan = self.fixture()
        q["fields"][0]["emoji"] = "直接答案"
        q["thought"] = "NEVER EXPOSE THIS"
        call.side_effect = [plan, q]
        with self.assertRaises(GenerationError) as ctx:
            generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual(ctx.exception.stage, "遊戲格式檢查")
        self.assertEqual(ctx.exception.diagnostics["draft"]["fields"][0]["emoji"], "直接答案")
        self.assertNotIn("NEVER EXPOSE", json.dumps(ctx.exception.diagnostics))

    @patch("market_emoji.generation.call_json")
    def test_candidate_limit_and_empty_key(self, call):
        q, article, plan = self.fixture()
        with self.assertRaises(GenerationError):
            generate_question(article, "Groq", "", "model")
        call.assert_not_called()
        call.side_effect = [plan, q]
        generate_question([article] * 8, "Groq", "test-secret", "model")
        self.assertEqual(len(call.call_args_list[0].args[4]["candidates"]), 5)


class NewsTests(unittest.TestCase):
    def test_recent_dated_feed_only(self):
        xml = '''<rss version="2.0"><channel><title>Sample</title>
        <item><title>近期公司新聞</title><link>https://example.com/new</link><pubDate>Sat, 19 Dec 2026 00:00:00 GMT</pubDate><description>&lt;b&gt;營收增加&lt;/b&gt;</description></item>
        <item><title>舊聞</title><link>https://example.com/old</link><pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate></item>
        <item><title>沒有日期</title><link>https://example.com/no-date</link></item></channel></rss>'''
        items = parse_feed(xml, "sample", now=datetime(2026, 12, 20, tzinfo=timezone.utc))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["summary"], "營收增加")


class InterfaceTests(unittest.TestCase):
    def test_ai_trace_only_after_ai_submission_and_cleared_on_reload(self):
        from market_emoji.ui import build_app
        demo = build_app()
        callbacks = {fn.fn.__name__: fn for fn in demo.fns.values() if fn.fn}
        for q in read_json("data/history.json"):
            answers = [f["answer"] for f in q["fields"]]
            result = callbacks["answer"].fn(new_round(q), {}, *answers)
            self.assertEqual(result[3], "")
            self.assertFalse(result[-2]["visible"])
            self.assertIn(q["background"], result[2])
            for field in q["fields"]:
                self.assertIn(field["explanation"], result[2])
        q = copy.deepcopy(q)
        q.update(id="ai-test", trace={"provider": "Groq", "retrieved_ids": ["apple"]})
        ai_result = callbacks["answer"].fn(new_round(q), {}, *[f["answer"] for f in q["fields"]])
        self.assertTrue(ai_result[-2]["visible"])
        self.assertIn("Groq", ai_result[3])
        loaded = callbacks["load_history"].fn(0)
        self.assertFalse(loaded[-2]["visible"])
        self.assertFalse(loaded[-2]["open"])
        incomplete = callbacks["answer"].fn(loaded[0], {}, None, None, None, None)
        self.assertEqual(len(incomplete), len(callbacks["answer"].outputs))

    def test_colab_launch_does_not_require_login(self):
        nb = read_json("猜市場_Colab.ipynb")
        launch = next("".join(c["source"]) for c in nb["cells"]
                      if c["cell_type"] == "code" and "from market_emoji.ui import" in "".join(c["source"]))
        mock_app = Mock()
        mock_app.queue.return_value = mock_app
        with patch("market_emoji.ui.build_app", return_value=mock_app), patch("builtins.print"):
            exec(compile(launch, "colab-launch", "exec"), {})
        self.assertNotIn("auth", mock_app.launch.call_args.kwargs)
        self.assertTrue(mock_app.launch.call_args.kwargs["share"])
        self.assertFalse(mock_app.launch.call_args.kwargs["run_history"])

    def test_build_interface_and_private_events(self):
        from market_emoji.ui import build_app
        demo = build_app()
        self.assertTrue(demo.config["components"])
        for dependency in demo.config["dependencies"]:
            self.assertEqual(dependency["api_visibility"], "private")

    def test_ui_callbacks_keep_first_score_and_clear_failed_key(self):
        from market_emoji.ui import build_app
        demo = build_app()
        callbacks = {fn.fn.__name__: fn for fn in demo.fns.values() if fn.fn}
        loaded = callbacks["load_history"].fn(0)
        self.assertEqual(len(loaded), len(callbacks["load_history"].outputs))
        state = loaded[0]
        hinted = callbacks["hint"].fn(state)
        answers = [f["answer"] for f in state["question"]["fields"]]
        result = callbacks["answer"].fn(hinted[0], {}, *answers)
        self.assertEqual(len(result), len(callbacks["answer"].outputs))
        self.assertEqual(result[1][state["question"]["id"]]["score"], 90)
        replay = callbacks["answer"].fn(state, result[1], *answers)
        self.assertEqual(replay[1][state["question"]["id"]]["score"], 90)
        failed = callbacks["make_ai"].fn("Groq", "test-key", "model", "AI 從候選新聞選題", [], None, "", "", "", "")
        self.assertEqual(len(failed), len(callbacks["make_ai"].outputs))
        self.assertEqual(failed[-3], "")
        self.assertEqual(failed[0], {"__type__": "update"})

    def test_next_month_and_copy_news(self):
        from market_emoji.ui import build_app
        demo = build_app()
        callbacks = {fn.fn.__name__: fn for fn in demo.fns.values() if fn.fn}
        next_month = callbacks["advance_history"].fn(0)
        self.assertEqual(next_month[0], 1)
        self.assertEqual(len(next_month), len(callbacks["advance_history"].outputs))
        self.assertEqual(callbacks["advance_history"].fn(11)[0], 0)
        article = {"title": "標題", "summary": "摘要", "url": "https://example.com", "date": "2026-12-20"}
        copied = callbacks["copy_selected"].fn([article], None)
        self.assertEqual(copied, ("使用貼上的素材", "標題", "摘要", "https://example.com", "2026-12-20"))

    def test_notebook_cells_compile(self):
        nb = json.loads((ROOT / "猜市場_Colab.ipynb").read_text(encoding="utf-8"))
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), "colab-cell", "exec")


if __name__ == "__main__":
    unittest.main()
