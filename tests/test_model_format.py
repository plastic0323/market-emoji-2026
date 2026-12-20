"""使用模擬回覆驗證格式容錯與診斷呈現，不呼叫外部模型。"""
import copy
import json
import unittest
from unittest.mock import Mock, patch

from market_emoji.diagnostics import format_report
from market_emoji.game import new_round, submit
from market_emoji.generation import generate_question, GenerationError
from market_emoji.model_format import normalize_connectors, ordered_fields, parse_json_object
from market_emoji.providers import call_json, ProviderError
from market_emoji.storage import read_json


def response_fixture():
    q = read_json("tests/fixtures/split_event.json")[0]
    article = {"title": "輝達宣布一股拆成十股", "summary": "輝達宣布一股拆成十股，使股東持有的股數變成原來的十倍。"}
    plan = {"suitable": True, "selected_index": 0, "template_id": "market", "reason": "標題與摘要足以拆成四格。",
            "connectors": q["connectors"], "evidence_quotes": [article["summary"]],
            "fields": [{"id": f["id"], "answer": f["answer"], "level": f["level"], "dictionary_id": ""} for f in q["fields"]]}
    return q, article, plan


class FormatRecoveryTests(unittest.TestCase):
    def test_missing_malformed_connectors_complete_generation_and_game(self):
        missing = object()
        cases = [missing, None, [], [""], ["", "，"], ["", "，", "，", "，"],
                 "因此", {"first": "，"}, [1, 2, 3], ["x" * 31, "", ""]]
        for value in cases:
            with self.subTest(value=str(value)):
                q, article, plan = response_fixture()
                if value is missing:
                    del plan["connectors"]
                else:
                    plan["connectors"] = value
                with patch("market_emoji.generation.call_json", side_effect=[plan, q]) as call:
                    generated = generate_question(article, "Groq", "test-secret", "model")
                self.assertEqual(generated["connectors"], ["，"] * 3)
                self.assertEqual([f["answer"] for f in generated["fields"]], [f["answer"] for f in plan["fields"]])
                self.assertEqual(submit(new_round(generated), [f["answer"] for f in generated["fields"]])["result"]["score"], 100)
                self.assertTrue(generated["trace"]["repairs"])
                self.assertEqual(call.call_count, 2)

    def test_valid_connectors_and_unambiguous_serialization(self):
        expected = ["", "，其中", "為"]
        notes = []
        self.assertEqual(normalize_connectors(expected, notes), expected)
        self.assertEqual(notes, [])
        self.assertEqual(normalize_connectors(json.dumps(expected), notes), expected)
        self.assertEqual(normalize_connectors([None, "，", None], notes), ["", "，", ""])
        self.assertEqual(len(notes), 2)

    def test_reorder_both_stages_keeps_correspondence(self):
        q, article, plan = response_fixture()
        expected = {f["id"]: f["emoji"] for f in q["fields"]}
        plan["fields"].reverse()
        q["fields"].reverse()
        with patch("market_emoji.generation.call_json", side_effect=[plan, q]):
            generated = generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual([f["id"] for f in generated["fields"]], ["subject", "event", "target", "result"])
        for field in generated["fields"]:
            self.assertEqual(field["emoji"], expected[field["id"]])

    def test_named_fields_string_index_boolean_and_plan_wrapper(self):
        q, article, plan = response_fixture()
        plan.update(suitable="true", selected_index="0")
        plan["fields"] = {f["id"]: f for f in plan["fields"]}
        q["fields"] = {f["id"]: f for f in q["fields"]}
        with patch("market_emoji.generation.call_json", side_effect=[{"plan": plan}, q]):
            generated = generate_question(article, "Gemini", "test-secret", "model")
        self.assertEqual(generated["trace"]["selected_index"], 0)
        self.assertEqual(len(generated["fields"]), 4)

    def test_duplicate_or_partial_ids_not_guessed(self):
        q, _, _ = response_fixture()
        for fields in (q["fields"][:3], [q["fields"][0]] * 4):
            with self.assertRaises(ValueError):
                ordered_fields(fields, [])
        del q["fields"][0]["id"]
        with self.assertRaises(ValueError):
            ordered_fields(q["fields"], [])

    def test_no_ids_uses_declared_four_slot_order(self):
        q, _, _ = response_fixture()
        for field in q["fields"]:
            del field["id"]
        fields = ordered_fields(q["fields"], [])
        self.assertEqual([f["id"] for f in fields], ["subject", "event", "target", "result"])

    def test_missing_answer_remains_error_without_fabrication(self):
        q, article, plan = response_fixture()
        del plan["fields"][2]["answer"]
        with patch("market_emoji.generation.call_json", return_value=plan) as call:
            with self.assertRaises(GenerationError):
                generate_question(article, "Groq", "test-secret", "model")
        self.assertEqual(call.call_count, 1)

    def test_missing_distractors_reports_field(self):
        q, article, plan = response_fixture()
        q["fields"][2]["options"] = [q["fields"][2]["answer"], "別的選項"]
        with patch("market_emoji.generation.call_json", side_effect=[plan, q]):
            with self.assertRaises(GenerationError) as ctx:
                generate_question(article, "Groq", "test-secret", "model")
        self.assertIn("影響對象", str(ctx.exception))
        self.assertIn("只有 1 個", str(ctx.exception))

    def test_fenced_json_only_not_truncated_or_prose(self):
        self.assertEqual(parse_json_object('```json\n{"ok":true}\n```'), {"ok": True})
        for malformed in ('{"ok":', '這是結果 {"ok":true}', '[]'):
            with self.assertRaises(ValueError):
                parse_json_object(malformed)

    @patch("market_emoji.providers.requests.post")
    def test_provider_accepts_fenced_json_without_second_call(self, post):
        post.return_value = Mock(ok=True)
        post.return_value.json.return_value = {"choices": [{"message": {"content": '```json\n{"ok":true}\n```'}}]}
        self.assertEqual(call_json("Groq", "test-secret", "model", "JSON", {}), {"ok": True})
        self.assertEqual(post.call_count, 1)

    @patch("market_emoji.providers.requests.post")
    def test_truncation_message_is_specific(self, post):
        post.return_value = Mock(ok=True)
        for provider, payload in (
            ("Groq", {"choices": [{"finish_reason": "length", "message": {"content": '{"ok":true}'}}]}),
            ("Gemini", {"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [{"text": '{"ok":true}'}]}}]})):
            post.return_value.json.return_value = payload
            with self.assertRaises(ProviderError) as ctx:
                call_json(provider, "test-secret", "model", "JSON", {})
            self.assertIn("長度上限", str(ctx.exception))


class ReadableDiagnosticsTests(unittest.TestCase):
    def test_summary_not_wall_of_json_or_all_rss_text(self):
        _, article, plan = response_fixture()
        article["summary"] = "非常冗長的RSS內容" * 1000
        report = format_report({"stage": "遊戲格式檢查", "selected_index": 0, "candidates": [article] * 5,
                                "plan": plan, "repairs": ["已補連接詞"], "warnings": []}, "影響對象缺少選項")
        self.assertIn("下一步", report)
        self.assertIn("四格規劃", report)
        self.assertIn("已補連接詞", report)
        self.assertNotIn("非常冗長的RSS內容", report)
        self.assertNotIn('"candidates":', report)
        self.assertLess(len(report), 2000)

    def test_ui_recovered_question_loads_and_failure_has_separate_json(self):
        from market_emoji.ui import build_app
        demo = build_app()
        callbacks = {fn.fn.__name__: fn for fn in demo.fns.values() if fn.fn}
        q, article, plan = response_fixture()
        del plan["connectors"]
        args = ("Groq", "test-secret", "model", "使用貼上的素材", [], None, article["title"], article["summary"], "", "")
        with patch("market_emoji.generation.call_json", side_effect=[plan, q]):
            output = callbacks["make_ai"].fn(*args)
        self.assertEqual(len(output), len(callbacks["make_ai"].outputs))
        self.assertEqual(output[0]["question"]["connectors"], ["，"] * 3)
        self.assertEqual(output[-3], "")  # key cleared
        self.assertEqual(output[-1], "")  # no raw successful answer leaked before play
        with patch("market_emoji.generation.call_json", return_value={"suitable": False, "reason": "欠缺具體事件"}):
            failed = callbacks["make_ai"].fn(*args)
        self.assertIn("下一步", failed[-2])
        self.assertIn("欠缺具體事件", failed[-2])
        self.assertIsInstance(json.loads(failed[-1]), dict)
        self.assertNotIn("test-secret", failed[-1])
        self.assertEqual(failed[0], {"__type__": "update"})


if __name__ == "__main__":
    unittest.main()
