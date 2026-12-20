import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import collect
import practical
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
        archive["created_at"] = "2026-12-20T10:00:00Z"
        older = {**archive, "id": 999, "created_at": "2026-12-20T09:00:00Z"}
        response = [runs, {"artifacts": [older, archive]}, payload.getvalue()]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, GITHUB_ACTIONS="true"),
            patch.object(collect, "fetch", side_effect=response) as fetch,
        ):
            folder = Path(tmp, "week")
            folder.mkdir()
            collect.restore(folder)
            self.assertTrue(fetch.call_args.args[0].endswith("/artifacts/2/zip"))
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
        facts = {
            "id": "rust:123",
            "name": "demo/app",
            "url": "https://github.com/demo/app",
            "commands": {"install": "cargo install app", "example": "app list"},
        }
        answer = {
            "title": "测试标题",
            "lead": "导语。",
            "summary": "摘要",
            "purpose": "先测试",
            "method": "按标题查询",
            "limits": "验证结果",
        }
        record = {"choices": [{"message": {"content": json.dumps(answer)}}]}
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
            self.assertEqual(write.model_copy(facts, "")[0]["method"], answer["method"])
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
                self.assertEqual(write.model_copy(facts, "")[0]["method"], answer["method"])
                payload = json.loads(opener.return_value.open.call_args.args[0].data)
                self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
            record["choices"][0]["finish_reason"] = "length"
            opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
            self.assertEqual(write.model_copy(facts, ""), (None, "模型输出被截断"))
            opener.return_value.open.side_effect = TimeoutError()
            self.assertIsNone(write.model_copy(facts, "")[0])
        for bad in ("伪造了 999 个星标", "<script>测试</script>", "请阅读 https://example.org"):
            with self.assertRaises(ValueError):
                write.validate(
                    {**answer, "lead": bad, "sections": [["示例", "运行"], ["检查", "版本"]]}, {}, ""
                )

    def test_flat_model_output_and_numeric_sources(self):
        env = {
            "OPENAI_BASE_URL": "https://example.org/v1",
            "OPENAI_MODEL": "Qwen4-test",
            "OPENAI_API_KEY": "test-key",
        }
        answer = {
            "title": "硬件选型",
            "summary": "应用场景",
            "lead": "选择合适的容量。",
            "purpose": "文档整理",
            "method": "统一内存为 128 GB",
            "limits": "需要复核",
        }
        url = "https://raw.githubusercontent.com/owner/project/main/24.json"
        obs = {
            "engine": "llama.cpp",
            "version": "b123",
            "model": "MyModel",
            "precision": "Q4_K_M",
            "context": 4096,
            "speed": 12.34,
            "measured": "2026-01-01",
            "recipe": url,
            "benchmark": url,
            "model_url": url,
        }
        facts = {
            "id": "ai:example",
            "name": "Example",
            "gb": 128,
            "sample": ["24"],
            "spec": url,
            "vendor": "https://www.amd.com",
            "shared": True,
            "memory_type": "LPDDR5X",
            "prices": [{"type": "首发价", "listing": "Example", "date": "2026-01-02", "usd": 1999}],
            **obs,
            "comparisons": [{**obs, "precision": "Q8_0", "speed": 9.87}],
        }
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:

            def response():
                record = {"choices": [{"message": {"content": json.dumps(answer)}}]}
                return io.BytesIO(json.dumps(record).encode())

            opener.return_value.open.return_value = response()
            result, _ = write.model_copy(facts, "")
            self.assertEqual(result["sections"][1], ["本地推理跑分", answer["method"]])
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

    def test_review_an_incomplete_lead_without_touching_commands(self):
        original = (
            "> 待审草稿 · 模型中文稿\n\n想找周会上说\n\n<!-- more -->\n\n```bash\nanarlog --version\n```"
        )
        facts = {"id": practical.ANARLOG}
        result = write.review_article(original, facts)
        self.assertIn("本地 SQLite", result)
        self.assertIn("anarlog --version", result)
        self.assertEqual(result, write.review_article(result, facts))

    def test_commands_are_sourced_not_generated(self):
        raw = b"Intro\n```bash\n$ cargo install tool --locked\ntool list  # list files\n```"
        self.assertEqual(
            practical.commands(raw, "owner/tool"),
            {"install": "cargo install tool --locked", "example": "tool list"},
        )
        for bad in (
            b"tool run | bash",
            b"tool run && other",
            b"tool delete",
            b"another list",
            b"tool --help",
        ):
            self.assertIsNone(practical.commands(raw.replace(b"tool list", bad), "owner/tool"))
        self.assertIsNone(practical.commands(raw, "owner/another"))

    def test_editorial_checks(self):
        draft = {
            "title": "硬件笔记",
            "summary": "配置价格",
            "lead": "占用 18.4 GB。",
            "sections": [["配置", "内存"], ["跑分", "比较"]],
        }
        write.validate(draft, {}, "18.40 GB")
        for text in ("占用 18 GB。", "数据不出机器。", "读取最后一列 DATE。", "第一列是 ID。"):
            with self.assertRaises(ValueError):
                write.validate({**draft, "lead": text}, {}, "18.40 GB")

    def test_keep_documented_example_if_model_omits_comment(self):
        env = {"OPENAI_BASE_URL": "https://example.org", "OPENAI_MODEL": "test", "OPENAI_API_KEY": "dummy"}
        story = {
            "id": practical.ANARLOG,
            "name": "fastrepl/anarlog",
            "url": "https://github.com/fastrepl/anarlog",
        }
        answer = {
            "title": "安装 Anarlog",
            "lead": "怎么查周会记录？",
            "summary": "使用本地工具导出会议记录",
        }
        record = {"choices": [{"message": {"content": json.dumps(answer)}}]}
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
            copy, mode = write.model_copy(story, "")
        self.assertEqual(mode, "模型中文稿")
        _, doc = write.render("2026-12-20", "rust", story, copy, mode)
        self.assertIn(answer["lead"], doc)
        self.assertIn("ANARLOG_DB_PATH", doc)
        self.assertIn("grep -n -C 2", doc)

    def test_reference_price_excludes_other_memory_tiers(self):
        item = {
            "scope": "representative_product_starting_price",
            "amount": 299,
            "region": "US",
            "currency": "USD",
            "as_of": "2026-12-01",
        }
        spec = {"name": "Test", "commercial": {"prices": [item]}}
        self.assertEqual(practical.prices(spec), [])
        item["scope"] = "manufacturer_launch_price"
        self.assertEqual(practical.prices(spec)[0]["usd"], 299)

    def test_approved_tables_and_commands_are_kept(self):
        for kind, facts, expected in [
            (
                "ai",
                {"name": "Ryzen AI Max+ 395", "id": practical.RYZEN},
                ["12,999", "14,899", "65.85", "55.52", "47.16", "38.6 秒", "7.6 秒"],
            ),
            (
                "rust",
                {
                    "name": "fastrepl/anarlog",
                    "id": practical.ANARLOG,
                    "url": "https://github.com/fastrepl/anarlog",
                },
                [
                    "brew install --cask anarlog",
                    "anarlog meetings list",
                    "anarlog meetings export",
                    "--kind summary",
                ],
            ),
        ]:
            path, text = write.render("2026-12-20", kind, facts, write.base_copy(facts), "资料")
            self.assertTrue(path.startswith("2026-12-20/"))
            for part in ["draft: true", "application/ld+json", *expected]:
                self.assertIn(part, text)

    def test_rewrite_once_and_preserve_prior_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "week"
            folder.mkdir()
            day = "2026-12-20"
            facts = {
                "id": practical.ANARLOG,
                "name": "fastrepl/anarlog",
                "url": "https://github.com/fastrepl/anarlog",
            }
            current = {"subjects": {"rust": facts}, "issues": []}
            (root / "input.json").write_text(json.dumps([current, ""]))
            old = folder / day / "rust-fastrepl-anarlog.md"
            old.parent.mkdir()
            old.write_text("draft: true\n旧文")
            state = folder / "index.json"
            state.write_text(
                json.dumps(
                    {
                        day: {
                            **current,
                            "files": {"rust": str(old.relative_to(folder))},
                            "modes": {"rust": "model"},
                        }
                    }
                )
            )
            with patch.object(write, "model_copy", return_value=(None, "超时")):
                write.write(folder, day)
            self.assertIn("旧文", old.read_text())
            with patch.object(
                write, "model_copy", return_value=(write.base_copy(facts), "模型中文稿")
            ) as gen:
                write.write(folder, day)
                write.write(folder, day)
                gen.assert_called_once()
            self.assertIn("anarlog meetings export", old.read_text())
            self.assertEqual(len(list(old.parent.glob("*.md"))), 1)
            self.assertTrue(practical.current_version(json.loads(state.read_text())[day], "rust"))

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
