import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import apps
import collect
import experiment
import market
import practical
import qwen4
import sources
import write


class Trial(unittest.TestCase):
    def test_reject_before_launch(self):
        with self.assertRaises(ValueError):
            write.write(Path("."), "2026-12-19")

    def test_artifact_restores_only_review_files(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as z:
            z.writestr("index.json", "{}")
            z.writestr("2026-12-20/ai-hardware.md", "review")
            z.writestr("blog/posts/other.md", "wrong")
            z.writestr("../bad.md", "wrong")
        runs = {
            "workflow_runs": [{"event": "schedule", "id": 4, "head_repository": {"full_name": collect.REPO}}]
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
        facts = market.comparison(market.checked_rows(market.DAY), market.DAY)
        answer = {
            "title": "测试标题",
            "lead": "这三台机器跑同一个模型，选哪个合适？",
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

    def test_readme_keeps_features_after_shell_redirect(self):
        raw = b"Intro\n```sh\ncat <<EOF\nscript\nEOF\n```\nLocal SQLite export"
        self.assertEqual(collect.readme_text(raw), "Intro Local SQLite export")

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

    def test_matched_prices_and_workload(self):
        rows = market.checked_rows(market.DAY)
        facts = market.comparison(rows, market.DAY)
        text = write.render(market.DAY, "ai", facts, write.base_copy(facts), "校验")[1]
        for value in (
            "13,749 元",
            "29,749 元",
            "86,749 元",
            "73,000 元",
            "Llama 2 7B",
            "0.71 秒",
            "3.58 秒",
            "11.2 秒",
            "draft: true",
        ):
            self.assertIn(value, text)
        self.assertEqual(market.checked_rows("2026-12-21"), [])
        for k, v in (
            ("day", "2026-12-19"),
            ("shipping", ""),
            ("shipping", "暂时缺货"),
            ("kind", "官方翻新"),
            ("model", "Other"),
            ("quant", "Q8_0"),
            ("tg_tokens", 64),
            ("pp_tokens", 4096),
            ("cny", 0),
            ("url", "https://www.apple.com/"),
        ):
            with self.subTest(k=k), self.assertRaises(ValueError):
                market.comparison([rows[0], {**rows[1], k: v}], market.DAY)
        with self.assertRaises(ValueError):
            market.comparison([rows[0], rows[0]], market.DAY)

    def test_requested_qwen_case_is_dated_and_keeps_missing_measurements(self):
        facts = collect.hardware(set(), "", 0, qwen4.DAY)
        with self.assertRaises(ValueError):
            qwen4.evidence("2026-12-21")
        self.assertEqual(len(facts["observations"]), 4)
        self.assertEqual({r["model"] for r in facts["observations"]}, {qwen4.MODEL})
        text = write.render(qwen4.DAY, "ai", facts, write.base_copy(facts), "校验")[1]
        for value in (
            "单卡",
            "34,999 元",
            "56,749 元",
            "20,999 元",
            "54,490 元",
            "未报告",
            "7.43 秒",
            "7.95 秒",
            "不完全相同",
            "draft: true",
        ):
            self.assertIn(value, text)
        title, summary = qwen4.metadata(facts)
        self.assertLessEqual(len(title), 60)
        self.assertLessEqual(len(summary), 125)
        for label in ("RTX 5090", "DGX Spark", "Mac Studio", "Ryzen AI Max+ 395"):
            self.assertIn(label, summary)
        self.assertIn("0.52 秒", text)
        self.assertTrue(
            practical.current_version(
                {"modes": {"tool": "model"}, "revisions": {"tool": practical.REVISION["tool"]}}, "tool"
            )
        )
        facts["observations"][0]["model"] = "other"
        with self.assertRaises(ValueError):
            practical.layout(facts)

    def test_registry_requires_same_workload(self):
        r = {
            "instance": "x",
            "precision": "int4",
            "engine": "mlx",
            "version": "v1",
            "output": 128,
            "context": 4096,
            "concurrency": 1,
        }
        k = market.registry_key(r)
        self.assertIsNotNone(k)
        for field in r:
            self.assertNotEqual(k, market.registry_key({**r, field: "different"}))
        self.assertIsNone(market.registry_key({**r, "output": None}))

    def test_receipt_must_match_project_arch_and_exit_code(self):
        name = "BurntSushi/ripgrep"
        demo = experiment.DEMOS[name]
        rows = [
            {"cmd": demo.first[1], "exit": 0, "stdout": "2:error disk full"},
            {"cmd": demo.second[1], "exit": 0, "stdout": "1-info start\n2:error disk full\n3-info done"},
        ]
        receipt = {
            "repo": name,
            "arch": "aarch64",
            "run": "123",
            "input": demo.setup,
            "install": experiment.install(demo),
            "results": rows,
        }
        f = {"name": name, "url": "https://github.com/" + name, "id": "tool:123", "trial": receipt}
        text = write.render(market.DAY, "tool", f, write.base_copy(f), "校验")[1]
        self.assertIn("2:error disk full", text)
        self.assertIn("3-info done", text)
        self.assertNotIn("runs/123", text)
        self.assertNotIn("ARM64", text)
        for bad in (
            {"repo": "unrelated"},
            {"run": "??"},
            {"input": "unexpected input"},
            {"results": [rows[0], {**rows[1], "cmd": "other"}]},
            {"results": [rows[0], {**rows[1], "exit": 1}]},
            {"results": [rows[0], {**rows[1], "stdout": "incomplete"}]},
            {"arch": "x86_64"},
            {"results": [{**rows[0], "exit": 1}]},
            {"results": []},
        ):
            with self.assertRaises(ValueError):
                practical.layout({**f, "trial": {**receipt, **bad}})

    def test_rewrite_once_and_preserve_prior_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "week"
            folder.mkdir()
            day = "2026-12-20"
            facts = market.comparison(market.checked_rows(day), day)
            current = {"subjects": {"ai": facts}, "issues": []}
            (root / "input.json").write_text(json.dumps([current, ""]))
            old = folder / day / "ai-old-topic.md"
            old.parent.mkdir()
            old.write_text("draft: true\n旧文")
            state = folder / "index.json"
            state.write_text(
                json.dumps(
                    {
                        day: {
                            **current,
                            "subjects": {"ai": {"name": "上版", "id": "ai:old"}},
                            "files": {"ai": str(old.relative_to(folder))},
                            "modes": {"ai": "model"},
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
            self.assertFalse(old.exists())
            self.assertIn("Llama 2 7B", next(old.parent.glob("*.md")).read_text())
            self.assertEqual(len(list(old.parent.glob("*.md"))), 1)
            self.assertTrue(practical.current_version(json.loads(state.read_text())[day], "ai"))

    def test_rank_by_fresh_stars_and_skip_repo_id(self):
        html = b'<article><h2><a href="/sample/reader"></a></h2>1,030 stars today</article>'
        item = {
            "full_name": "sample/reader",
            "id": 42,
            "created_at": "2026-11-20",
            "language": "Rust",
            "stargazers_count": 3000,
            "archived": False,
            "fork": False,
            "description": "AI desktop PDF reader",
        }
        daily = collect.trending(html.decode())
        self.assertEqual(daily[item["full_name"]], 1030)
        item["license"] = {"spdx_id": "MIT"}
        for key in ("rust:42", "tool:42", "ai:app-42"):
            a, stats = apps.candidates(
                {item["full_name"]: item}, daily, sources.Radar("2026-12-21"), collect.FIRST, {}, {key}, ""
            )
            self.assertFalse(a)
            self.assertEqual(stats, {"42": 3000})


if __name__ == "__main__":
    unittest.main()
