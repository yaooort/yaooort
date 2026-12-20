import json
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import ai
import collect
import publish
import rustlib
import sources
import write

DAY = "2026-12-21"
SCHEDULE = {
    "GITHUB_EVENT_NAME": "schedule",
    "GITHUB_REPOSITORY": "yaooort/yaooort",
    "GITHUB_REF": "refs/heads/main",
    "GITHUB_RUN_ATTEMPT": "1",
}


class Daily(unittest.TestCase):
    def test_no_manual_preview_or_early_publish(self):
        clock = datetime(2026, 12, 21, 8, 17)
        self.assertTrue(publish.window(DAY, SCHEDULE, clock))
        for update in (
            {"GITHUB_EVENT_NAME": "workflow_dispatch"},
            {"GITHUB_RUN_ATTEMPT": "2"},
            {"GITHUB_REF": "refs/heads/test"},
            {"OORT_PUBLISH": "off"},
            {"GITHUB_REPOSITORY": "some/fork"},
        ):
            self.assertFalse(publish.window(DAY, {**SCHEDULE, **update}, clock))
        self.assertFalse(publish.window(DAY, SCHEDULE, clock.replace(hour=7)))
        self.assertFalse(publish.window("2026-12-20", SCHEDULE, clock.replace(day=20)))
        self.assertFalse(publish.window(DAY, SCHEDULE, clock.replace(day=22)))
        self.assertTrue(publish.window("2027-02-01", SCHEDULE, datetime(2027, 2, 1, 10, 30)))

    def test_partial_day_cannot_be_overwritten(self):
        with TemporaryDirectory() as tmp, patch.object(publish, "POSTS", Path(tmp)):
            self.assertTrue(publish.due(DAY))
            Path(tmp, DAY + "-ai-topic.md").touch()
            with self.assertRaises(ValueError):
                publish.due(DAY)
            Path(tmp, DAY + "-rust-topic.md").touch()
            self.assertFalse(publish.due(DAY))

    def test_history_is_bounded_and_excludes_this_day(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "index.json").write_text(json.dumps({"2026-12-09": {}, "2026-12-20": {}, DAY: {}}))
            self.assertEqual(list(collect.stored(d, datetime.fromisoformat(DAY).date())), ["2026-12-20"])

    def test_prices_use_store_panel_and_not_reference_or_coupon(self):
        html = '极摩客 EVO-X2 Ryzen AI Max+ 395/128GB/2TB 参考报价 ￥15799 <dl class="price__b2c">在售电商： 京东 ¥20999</dl>'
        self.assertEqual(sources.offer("395", html, DAY)["cny"], 20999)
        for wrong in (
            html.replace("在售电商", "参考报价"),
            html.replace("128GB", "64GB"),
            html + " 暂时缺货",
            html.replace("20999", "0"),
        ):
            self.assertIsNone(sources.offer("395", wrong, DAY))
        tb = "全新 RTX5090 32G 商城：淘宝 53000 优惠价 54000 在售价 活动周期： 2026年12月1日 - 2026年12月21日"
        self.assertEqual(sources.offer("5090", tb, DAY)["cny"], 54000)
        self.assertIsNone(sources.offer("5090", tb, "2026-12-22"))
        self.assertIsNone(sources.offer("5090", tb.replace("5090", "5090D"), DAY))
        self.assertIsNone(sources.direct_price("京东安全验证", "395"))

    def test_matching_ignores_cpu_aliases_and_hidden_acceleration(self):
        machine = {
            "gpuName": "RTX 5090",
            "gpuCount": 1,
            "hwClass": "DISCRETE_GPU",
            "vramGb": 32,
            "cpu": "Ryzen AI MAX 395",
        }
        row = {
            "hardware": machine,
            "id": "1234567890123",
            "model": {"hfId": "Qwen/demo"},
            "batchSize": 1,
            "engine": {"engineName": "llama.cpp", "quantization": "Q4_K_M"},
            "createdAt": DAY,
            "tokSOut": 40,
            "outputTokens": 128,
            "promptTokens": 512,
            "contextLength": 2048,
            "user": {"email": "private"},
        }
        r = ai.measurement(row, "5090", "Qwen/demo", DAY)
        self.assertNotIn("private", str(r))
        self.assertFalse(ai.same_device(machine, "395"))
        for update in (
            {"batchSize": 2},
            {"notes": "using DFlash"},
            {"engineFlags": {"commandSnippet": "--spec-type ngram"}},
            {"model": {"hfId": "unknown/demo"}},
            {"engineFlags": {"mtpEnabled": True}},
            {"hardware": {**machine, "gpuName": "RTX 5090D"}},
            {"promptTokens": 0},
            {"createdAt": "2024-12-12"},
        ):
            self.assertIsNone(ai.measurement({**row, **update}, "5090", "Qwen/demo", DAY))
        second = {**r, "key": "395"}
        for key in ("quant", "engine", "model"):
            self.assertFalse(ai.best_group([r, {**second, key: "other"}]))
        group = ai.best_group([r, second, {**second, "output": 256, "speed": 1000}])
        self.assertEqual(len(group), 2)
        self.assertEqual({v["speed"] for v in group}, {40})

    def test_hf_shards_must_be_complete_and_from_original_model(self):
        files = [{"rfilename": f"Q4_K_M/test-Q4_K_M-0000{i}-of-00002.gguf", "size": 100} for i in (1, 2)]
        data = {"siblings": files, "cardData": {"base_model": ["Qwen/test"]}, "sha": "a" * 40}
        self.assertEqual(ai.quants(data, "Qwen/test")[0]["size"], 200)
        self.assertFalse(ai.quants({**data, "siblings": files[:1]}, "Qwen/test"))
        self.assertFalse(ai.quants(data, "foo/test"))

    def test_approved_rust_examples_only(self):
        for name in rustlib.EXAMPLES:
            self.assertTrue(rustlib.program(name)[1].startswith("fn main()"))
        self.assertIn("hello World", rustlib.program("demo", "is_ascii")[1])
        for name, fn in [("bad;command", "to_lower"), ("some-crate", "unsafe"), ("test", "to_string();")]:
            with self.assertRaises(ValueError):
                rustlib.program(name, fn)

    def test_unknown_chinese_prices_rejected(self):
        for text in ("一万元到五万元的预算", "可以替代 Makefile", "成交价为三千元"):
            with self.assertRaises(ValueError):
                write.validate(
                    {
                        "title": "安装方法",
                        "summary": "测试的内容",
                        "lead": text,
                        "sections": [["使用示例", ""], ["执行结果", ""]],
                    },
                    {},
                    "",
                )

    def test_one_ad_and_one_heading(self):
        item = {
            "id": "rust:123",
            "name": "test/project",
            "url": "https://github.com/test/project",
            "trial": {
                "arch": "aarch64",
                "repo": "test/project",
                "run": "321",
                "install": "apt-get install project",
                "input": "demo",
                "results": [
                    {"exit": 0, "cmd": "project --version", "stdout": "version"},
                    {"exit": 0, "cmd": "project demo", "stdout": "ok"},
                ],
            },
        }
        copy = {
            **write.base_copy(item),
            "lead": "怎么查看实际运行的数据？",
            "summary": "在容器里测试这个命令的实际输出。",
        }
        _, raw = write.render(DAY, "rust", item, copy, "模型中文稿")
        result = publish.public(raw, DAY, "rust", item["id"])
        meta, body = publish.fields(result)
        self.assertFalse(meta["draft"])
        self.assertNotIn("待审草稿", body)
        self.assertNotIn("\n# ", body)
        self.assertEqual(body.count(publish.AD), 1)
        self.assertIn(publish.address(meta), str(meta["head"]))
        for wrong in (
            raw.replace("模型中文稿", "中文基础稿"),
            raw + publish.AD,
            raw.replace("sponsored", ""),
            raw.replace("draft: true", "draft: false"),
        ):
            with self.assertRaises(ValueError):
                publish.public(wrong, DAY, "rust", item["id"])

    def test_schedule_must_have_two_model_drafts(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for subjects in ({"ai": {}}, {"ai": {}, "rust": {}}):
                (d / "index.json").write_text(json.dumps({DAY: {"subjects": subjects, "issues": []}}))
                with self.assertRaises(ValueError):
                    publish.pair(d, DAY)

    def test_empty_release_paraphrases_rejected(self):
        facts = {
            "notes": [
                {
                    "note": "Fix Linux setup",
                    "description": "On Linux a headless terminal should print a URL.",
                }
            ]
            * 3
        }
        for text in (
            "点击原文链接即可阅读改动信息。",
            "此次发布有很多未提供给大家的文字，只要打开原始改动就可以了解所有详细变更范围。",
        ):
            with self.assertRaises(ValueError):
                ai.translated(
                    {"changes": [{"heading": "改动记录", "text": text}] * 3, "lead": "改了什么？"}, facts
                )

    def test_rss_fallback_excludes_old_or_other_subreddits(self):
        radar = sources.Radar(DAY)
        hits = [
            {
                "url": "https://www.reddit.com/r/" + name + "/comments/abc",
                "title": "topic",
                "created_at": stamp,
            }
            for name, stamp in [("LocalLLaMA", DAY), ("LocalLLM", DAY), ("LocalLLaMA", "2020-01-01")]
        ]
        with patch.object(
            radar, "get", side_effect=lambda name, url, parse: parse(json.dumps({"hits": hits}))
        ):
            self.assertEqual(radar.indexed("LocalLLaMA"), ["topic"])

    def test_no_hidden_unverified_number(self):
        with self.assertRaises(ValueError):
            write.validate(
                {
                    "title": "硬件对比",
                    "summary": "同模型跑分",
                    "lead": "一万元到五万元的预算差。",
                    "sections": [["操作", ""], ["输出", ""]],
                },
                {},
                "20999 54490",
            )
