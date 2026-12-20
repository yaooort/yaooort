import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import collect
import write


class Trial(unittest.TestCase):
    def test_only_seven_dates(self):
        self.assertEqual((collect.LAST - collect.FIRST).days, 6)
        with self.assertRaises(ValueError):
            write.write(Path("."), "2026-12-27")

    def test_artifact_restores_only_review_files(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as z:
            z.writestr("index.json", "{}")
            z.writestr("2026-12-20/ai-hardware.md", "review")
            z.writestr("blog/posts/other.md", "wrong")
            z.writestr("../bad.md", "wrong")
        runs = {
            "workflow_runs": [
                {"event": "schedule", "id": 4, "head_repository": {"full_name": collect.REPO}}
            ]
        }
        archive = {"name": "oort-drafts-20261220-4-1", "expired": False, "id": 2, "workflow_run": {"id": 4}}
        response = [runs, {"artifacts": [archive]}, payload.getvalue()]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, GITHUB_ACTIONS="true"),
            patch.object(collect, "fetch", side_effect=response),
        ):
            folder = Path(tmp, "week")
            folder.mkdir()
            collect.restore(folder)
            self.assertEqual(
                sorted(x.name for x in Path(tmp).rglob("*") if x.is_file()),
                ["ai-hardware.md", "index.json"],
            )

    def test_hn_counts_topics_instead_of_replies(self):
        hit = {"story_id": 20, "created_at_i": 900, "comment_text": "DGX Spark for llama inference"}
        with patch.object(
            collect, "optional", return_value={"hits": [hit, hit, {**hit, "comment_text": "Other topic"}]}
        ):
            summary = collect.discussion("DGX Spark", 1000)
        self.assertEqual(summary["week"], 1)
        self.assertEqual(summary["month"], 1)

    def test_api_and_fallback(self):
        env = {
            "OPENAI_BASE_URL": "https://api.example.org/v1",
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
        }
        answer = {
            "title": "测试标题",
            "lead": "导语",
            "summary": "摘要",
            "sections": [["用法", "先测试"], ["限制", "验证结果"]],
        }
        record = {"choices": [{"message": {"content": json.dumps(answer)}}]}
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
            self.assertEqual(write.model_copy({}, "")[0], answer)
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "https://api.example.org/v1/chat/completions")
            self.assertTrue(req.get_header("User-agent").startswith("Oort-Drafts/"))
            self.assertEqual(req.get_header("Accept"), "application/json")
            data = json.loads(req.data)
            self.assertEqual(data["response_format"], {"type": "json_object"})
            self.assertNotIn("chat_template_kwargs", data)
            with patch.dict(os.environ, OPENAI_MODEL="Qwen4-test"):
                record["choices"][0]["message"]["content"] = "<think></think>\n" + json.dumps(answer)
                opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
                self.assertEqual(write.model_copy({}, "")[0], answer)
                payload = json.loads(opener.return_value.open.call_args.args[0].data)
                self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
            record["choices"][0]["finish_reason"] = "length"
            opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
            self.assertEqual(write.model_copy({}, ""), (None, "模型输出被截断"))
            opener.return_value.open.side_effect = TimeoutError()
            self.assertIsNone(write.model_copy({}, "")[0])
        for bad in ("伪造了 999 个星标", "<script>测试</script>", "请阅读 https://example.org"):
            with self.assertRaises(ValueError):
                write.validate({**answer, "lead": bad}, {}, "")

    def test_flat_model_output_and_numeric_sources(self):
        env = {
            "OPENAI_BASE_URL": "https://example.org/v1",
            "OPENAI_MODEL": "Qwen4-test",
            "OPENAI_API_KEY": "test-key",
        }
        answer = {
            "title": "硬件选型",
            "summary": "应用场景",
            "lead": "选择合适的容量",
            "purpose": "文档整理",
            "method": "统一内存为 128 GB",
            "limits": "需要复核",
        }
        facts = {"id": "ai:example", "gb": 128, "sample": ["24"], "url": "https://example.org/24"}
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:

            def response():
                record = {"choices": [{"message": {"content": json.dumps(answer)}}]}
                return io.BytesIO(json.dumps(record).encode())

            opener.return_value.open.return_value = response()
            result, _ = write.model_copy(facts, "")
            self.assertEqual(result["sections"][1], ["怎样读这条跑分", answer["method"]])
            answer["method"] = "有 24 GB 显存"
            opener.return_value.open.return_value = response()
            self.assertIsNone(write.model_copy(facts, "")[0])

    def test_review_only_changes_the_lead_and_is_repeatable(self):
        header = "> 待审草稿 · 模型中文稿\n\n"
        body = "\n\n## 数据\n\n12.97 token/s"
        facts = {"name": "设备", "model": "Qwopus3.5-27B-v3", "gb": 128, "shared": True}
        corrected = write.review_lead(header + "二十多亿参数的模型。" + body, facts)
        self.assertIn(facts["model"], corrected)
        self.assertNotIn("二十多亿", corrected)
        self.assertTrue(corrected.endswith(body))
        self.assertEqual(write.review_lead(corrected, facts), corrected)
        self.assertEqual(
            write.review_lead(header + "笔记存到本地。这种" + body, {}), header + "笔记存到本地。" + body
        )

    def test_readme_keeps_features_after_shell_redirect(self):
        raw = b"Intro\n```sh\ncat <<EOF\nscript\nEOF\n```\nLocal SQLite export"
        self.assertEqual(collect.readme_text(raw), "Intro Local SQLite export")

    def test_rank_by_fresh_stars_and_skip_repo_id(self):
        html = b'<article><h2><a href="/owner/new"></a></h2>1,030 stars today</article>'
        item = {
            "full_name": "owner/new",
            "id": 42,
            "language": "Rust",
            "stargazers_count": 3000,
            "archived": False,
            "fork": False,
            "description": "Database",
        }
        with patch.object(collect, "optional", side_effect=[html, {"items": [item]}]):
            result, stats, _ = collect.rust(collect.FIRST, {}, {"rust:42"}, "")
            self.assertIsNone(result)
            self.assertEqual(stats, {"42": 3000})
        self.assertEqual(collect.trending(html.decode()), {"owner/new": 1030})


if __name__ == "__main__":
    unittest.main()
