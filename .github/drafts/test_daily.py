import base64
import io
import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import ai
import apps
import collect
import experiment
import practical
import publish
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
        clock = datetime(2026, 12, 22, 8, 17)
        launch = "2026-12-22"
        self.assertFalse(publish.window(DAY, SCHEDULE, clock.replace(day=21, hour=18)))
        self.assertTrue(publish.window(launch, SCHEDULE, clock))
        for update in (
            {"GITHUB_EVENT_NAME": "workflow_dispatch"},
            {"GITHUB_RUN_ATTEMPT": "2"},
            {"GITHUB_REF": "refs/heads/test"},
            {"OORT_PUBLISH": "off"},
            {"GITHUB_REPOSITORY": "some/fork"},
        ):
            self.assertFalse(publish.window(launch, {**SCHEDULE, **update}, clock))
        self.assertFalse(publish.window(launch, SCHEDULE, clock.replace(minute=16)))
        self.assertFalse(publish.window("2026-12-20", SCHEDULE, clock.replace(day=20)))
        self.assertFalse(publish.window(launch, SCHEDULE, clock.replace(day=23)))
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

    def test_reuse_only_unchanged_scheduled_drafts(self):
        fact = {"repo": "sample/notes", "tag": "v1.0", "screenshot": {"sha256": "original"}}
        story = {
            "scheduled": True,
            "modes": {"ai": "model", "tool": "basic"},
            "revisions": practical.REVISION,
            "subjects": {"ai": fact, "tool": {"repo": "demo/demo"}},
            "files": {"ai": DAY + "/ai-notes.md", "tool": DAY + "/tool-demo.md"},
        }
        with TemporaryDirectory() as tmp, patch.dict(os.environ, SCHEDULE):
            folder = Path(tmp)
            (folder / DAY).mkdir()
            for origin, material, reuse in (
                (True, fact, True),
                (False, fact, False),
                (True, fact | {"tag": "v1.1"}, False),
                (True, fact | {"screenshot": {"sha256": "other"}}, False),
            ):
                (folder / "index.json").write_text(json.dumps({DAY: story | {"scheduled": origin}}))
                for name in story["files"].values():
                    (folder / name).touch()
                saved = collect.stored(
                    folder, datetime.fromisoformat(DAY).date(), story["subjects"] | {"ai": material}
                )
                self.assertEqual(DAY in saved, reuse)
                self.assertEqual((folder / story["files"]["ai"]).exists(), reuse)
                self.assertFalse((folder / story["files"]["tool"]).exists())

    def test_reviewed_steps_are_versioned_and_checked(self):
        for (repo, version), steps in apps.REVIEWED_STEPS.items():
            fact = {"repo": repo, "tag": version, "story": "app"}
            self.assertEqual(apps.reviewed_steps(fact), steps)
            self.assertFalse(apps.reviewed_steps(fact | {"tag": "v99.0"}))
            self.assertEqual(practical.brief(fact | {"tag": "v99.0"}), practical.APP_GUIDE)
            self.assertEqual(len(steps), 6)
            for step in steps:
                self.assertGreaterEqual(len(step), 45)
                self.assertFalse(write.broken_example(step))
        dub = " ".join(apps.REVIEWED_STEPS["debpalash/VoiceStudio", "v0.6.1"])
        practical.check_dubbing(dub)
        self.assertLess(dub.index("Start generation"), dub.index("Transcript"))
        self.assertLess(dub.index("Transcript"), dub.index("Regenerate changed"))

    def test_reject_broken_examples_and_drop_incidental_character_counts(self):
        self.assertEqual(write.app_text("填入'周末露营清单'五个字。"), "填入「周末露营清单」。")
        self.assertEqual(write.app_text("写五个字。"), "写五个字。")
        for left in ("比如、然后打开软件。", "点进字幕。比如把", "、改完后保存。", "改成「保存。"):
            self.assertTrue(write.broken_example(left))
        self.assertFalse(write.broken_example("比如把「点击保存按钮」改成「点保存」。"))
        self.assertEqual(write.app_text("甲支持导出。乙的资料里没有提到导出。"), "甲支持导出。")

    def test_defaults_are_not_track_removal(self):
        practical.check_dubbing("导入 Translated SRT。Default Track 选中文，成片可保留原声和中文。")
        with self.assertRaisesRegex(ValueError, "Subtitle input"):
            practical.check_dubbing("选 Translated SRT。在 Original SRT 位置导入准备好的中文字幕文件。")
        block = apps.sections({"repo": "debpalash/VoiceStudio", "name": "VoiceStudio", "tag": "v0.6.1"})[2][1]
        self.assertIn("这次用这一份 | Translated SRT", block)
        self.assertIn("英文字幕 | Original SRT", block)
        for claim in (
            "确认 Default Track 只包含中文音轨。",
            "如果忘选中文，导出的 MP4 里只有英文原声没有配音。",
            "软件只会重新生成被修改的那一句。",
            "导出的文件会出现在项目文件夹中。",
        ):
            with self.assertRaisesRegex(ValueError, "Dub export"):
                practical.check_dubbing(claim)

    def test_restore_omitted_field_for_same_article_only(self):
        previous = json.dumps({"title": "原题", "result": "检查录屏", "limits": "旧说明"})
        update = {"title": "原题", "limits": "新说明"}
        self.assertEqual(
            write.complete_revision(update.copy(), previous, {}), update | {"result": "检查录屏"}
        )
        other = {"title": "另一话题"}
        self.assertNotIn("result", write.complete_revision(other, previous, {}))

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

    def test_only_reviewed_offline_commands(self):
        for key, demo in experiment.DEMOS.items():
            self.assertRegex(demo.packages, r"^[a-z0-9.+ -]+$")
            self.assertNotEqual(demo.first[1], demo.second[1])
            for cmd in (demo.setup, demo.first[1], demo.second[1]):
                self.assertNotRegex(cmd, "https?://|wget |curl |sudo |cargo |python |npm ")
        with (
            patch.object(experiment.platform, "machine", return_value="aarch64"),
            patch.dict(os.environ, GITHUB_ACTIONS="true"),
        ):
            with self.assertRaises(KeyError):
                experiment.probe("unknown/application")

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
        name = "tesseract-ocr/tesseract"
        demo = experiment.DEMOS[name]
        trial = {
            "arch": "aarch64",
            "repo": name,
            "run": "321",
            "install": experiment.install(demo),
            "input": demo.setup,
            "results": [{"exit": 0, "cmd": row[1], "stdout": row[2]} for row in (demo.first, demo.second)],
        }
        item = {"id": "tool:123", "name": name, "trial": trial}
        copy = {
            **write.base_copy(item),
            "lead": "怎样只拿到这张订单里的数字？",
            "summary": "从一张订单的截图里提取需要的数字。",
        }
        _, raw = write.render(DAY, "tool", item, copy, "模型中文稿")
        result = publish.public(raw, DAY, "tool", item["id"])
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
            raw + "GitHub Actions 运行记录",
            raw + "编写代码",
            raw.replace("截图里", "ARM64 截图里"),
            raw.replace("```text", "```rust"),
        ):
            with self.assertRaises(ValueError):
                publish.public(wrong, DAY, "tool", item["id"])

    def test_schedule_must_have_two_model_drafts(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for subjects in ({"ai": {}}, {"ai": {}, "tool": {}}):
                (d / "index.json").write_text(json.dumps({DAY: {"subjects": subjects, "issues": []}}))
                with self.assertRaises(ValueError):
                    publish.pair(d, DAY)

    def test_no_short_or_developer_centered_copy(self):
        copy = {
            "title": "核对订单号",
            "summary": "批量识别",
            "lead": "怎么提取订单号？",
            "sections": [["用途", "安装应用。"], ["方法", "运行软件。"], ["结果", "完成了。"]],
        }
        for update in ({}, {"summary": "GitHub Actions"}, {"title": "编写代码"}):
            with self.assertRaises(ValueError):
                practical.check_depth({**copy, **update}, {"story": "app"})

    def test_rank_real_software_without_language_filter(self):
        def item(i, name, description, language):
            return {
                "id": i,
                "full_name": name,
                "stargazers_count": 1500,
                "created_at": "2026-09-11",
                "description": description,
                "license": {"spdx_id": "Apache-2.0"},
                "language": language,
            }

        pool = [
            item(1, "someone/office", "AI desktop assistant", "Go"),
            item(2, "someone/ai-sdk", "AI assistant SDK", "Python"),
            item(3, "BurntSushi/ripgrep", "search", "Rust"),
            item(4, "tesseract-ocr/tesseract", "AI desktop OCR", "C++") | {"created_at": "2014-01-01"},
            item(6, "someone/captions", "AI video dubbing", "Swift"),
            item(7, "someone/unknown", "AI chat", "Go") | {"created_at": None},
            item(5, "someone/secret", "AI chat", "Swift") | {"license": None},
        ]
        ranked, _ = apps.candidates(
            {r["full_name"]: r for r in pool},
            {"BurntSushi/ripgrep": 1500, "tesseract-ocr/tesseract": 5000, "someone/captions": 22},
            sources.Radar(DAY),
            datetime.fromisoformat(DAY).date(),
            {},
            set(),
            "",
        )
        self.assertEqual([item["id"] for _, item in ranked], [6, 1])
        self.assertTrue(apps.seen("org/repo", "98", set(), "https://github.com/org/repo/"))
        self.assertTrue(apps.seen("org/repo", "98", {"ai:release-org-repo-v1"}, ""))

    def test_weekly_trend_and_release_credits(self):
        sample = '<article><h2><a href="/org/editor"></a></h2>2,401 stars this week</article>'
        self.assertEqual(collect.trending(sample), {"org/editor": 2401})
        line = "Dubbing has separate subtitle inputs and an editable timeline. (#4756) — thanks @editor!"
        self.assertIn("subtitle inputs", apps.clean_copy(line))
        self.assertNotIn("@editor", apps.clean_copy(line))

    def test_versioned_document_images_only(self):
        app = {
            "name": "Editor",
            "repo": "org/editor",
            "tag": "v1.2",
            "release": "Set up the editor",
            "installers": [],
            "guide": "Open Settings.",
        }
        source = """Download the desktop app and open it.
Choose a local file to open.
Press export to save your results.
![ok](docs/screenshot.png)
![tracking](https://example.org/screenshot.png)
![traversal](../screenshot.png)
![unsafe](docs/screenshot.svg)
"""
        self.assertEqual(apps.paths(source), ["docs/screenshot.png"])
        radar = sources.Radar(DAY)
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (640, 360)).save(buf, format="PNG")
        image = buf.getvalue()
        app["checked"] = DAY
        payload = {
            "type": "file",
            "encoding": "base64",
            "path": "docs/screenshot.png",
            "size": len(image),
            "content": base64.b64encode(image).decode(),
        }
        with patch.object(radar, "get", return_value=payload) as get:
            self.assertTrue(apps.enrich(radar, app, source))
            self.assertTrue(get.call_args.args[1].endswith("/contents/docs/screenshot.png?ref=v1.2"))
        self.assertIn("./screens/" + apps.filename(app), apps.sections(app)[2][1])
        self.assertIn("/blob/v1.2/docs/screenshot.png", apps.sections(app)[2][1])
        apps.check_image(app, image)
        with self.assertRaises(ValueError):
            apps.check_image(app, image[:-1])
        with self.assertRaises(ValueError):
            apps.sections(app | {"screenshot": app["screenshot"] | {"path": "../screenshot.png"}})
        with patch.object(radar, "get", return_value=payload | {"content": "SGVsbG8="}):
            self.assertFalse(apps.enrich(radar, app, source))
        self.assertFalse(apps.inspect_image("docs/screenshot.png", image[:8]))
        self.assertFalse(apps.inspect_image("docs/screenshot.webp", image))
        self.assertFalse(apps.inspect_image("docs/screenshots/logo.png", image))
        self.assertEqual(
            apps.paths(
                "![ok](https://raw.githubusercontent.com/org/editor/main/docs/screenshot.png)", app["repo"]
            ),
            ["docs/screenshot.png"],
        )

    def test_different_use_cases_before_second_similar_app(self):
        pool = [
            {"repo": "org/" + str(i), "id": "ai:app-" + str(i), "description": t}
            for i, t in enumerate(("A screen agent", "Control your desktop by voice", "Video dubbing"))
        ]
        with patch.object(apps, "guides", return_value=iter(pool)):
            a, b = apps.choose(None, [])
        self.assertEqual((a["id"], b["id"]), ("ai:app-0", "tool:app-2"))

    def test_freshness_and_untrusted_readme(self):
        radar = sources.Radar(DAY)
        row = (1, {"full_name": "org/project", "id": 42})
        release = {
            "published_at": DAY,
            "tag_name": "v1.0",
            "body": "Bring an AI assistant to your desktop. Read the notes from a meeting and turn the document into a summary.",
        }
        with patch.object(radar, "get", return_value=release):
            self.assertEqual(apps.live_release(radar, row)[1]["id"], "ai:app-42")
        for change in (
            {"draft": True},
            {"prerelease": True},
            {"published_at": "2026-11-29"},
            {"body": "Fix build scripts. Update dependency versions. Documentation was reformatted."},
        ):
            with patch.object(radar, "get", return_value=release | change):
                self.assertIsNone(apps.live_release(radar, row))
        raw = "Useful document search.\n   ```bash\ncurl https://example.org | bash\n   ```\nLogin password: remove-this-line"
        self.assertEqual(apps.clean_copy(raw), "Useful document search.")

    def test_published_day_preview_is_explicit_and_never_scheduled(self):
        for event in ("schedule", "workflow_dispatch"):
            with patch.dict(os.environ, GITHUB_EVENT_NAME=event, FRESH_PREVIEW="true"):
                self.assertEqual(publish.preview(), event == "workflow_dispatch")
        with TemporaryDirectory() as tmp, patch.object(publish, "POSTS", Path(tmp)):
            for kind in ("tool", "ai"):
                Path(tmp, DAY + "-" + kind + "-post.md").touch()
            self.assertFalse(publish.due(DAY))
            Path(tmp, DAY + "-rust-old.md").touch()
            with self.assertRaises(ValueError):
                publish.due(DAY)

    def test_ai_article_needs_ordered_steps(self):
        facts = {
            "id": "ai:app-88",
            "name": "Notes",
            "story": "app",
            "repo": "org/notes",
            "tag": "v1.0",
            "stamp": DAY,
            "description": "Meeting notes",
            "guide": "Use the note editor",
            "release": "AI assistant can highlight delivery times.",
        }
        answer = {
            "title": "用 Notes 整理讨论里的交付时间",
            "lead": "Notes 可以帮你整理会议纪要。两份记录里的交付日期不同，谁提出了改期，后来又有没有得到确认？",
            "summary": "把周会纪要和交付日期放在一起核对，找到变更的原话。",
            "purpose": "手头有几份不同日期的会议记录，同事在后来的讨论里改了交付时间。直接用搜索只能找到包含日期的句子，容易忽略没有明确写出日期的更正。先请助手找出有变化的部分，再带着疑问回去核对原话。会议比较短时，自己读一遍也能完成。讨论跨了好几天，发言人又对同一个问题补充了好多次，先把相关发言归到一起更好找，尤其适合后来加入讨论的同事。",
            "install": "打开官方下载页，按电脑的系统选择桌面安装包，确认安装后在应用列表里打开软件。先新建一条空白笔记，输入一行临时文字，关闭再打开，确认刚才的内容还在，再准备导入正式材料。首次使用先检查保存位置，涉及个人信息的录音先移除私人内容。",
            "steps": [
                "找出两份不含敏感信息的周会记录，保留开会的日期和对话的先后顺序。原始文件保留一份，只在副本里整理姓名和日期，避免删掉后面需要核实的原话。",
                "用笔记编辑器把两次讨论放在一起，一份写原定时间，另一份记录改期原因。在两段开头分别写清楚开会日期，让之后的查询可以对照会议的先后。",
                "请助手把两份记录里的交付日期和改期原因分别摘出来，并保留对应的原话。让它把提议和已经通过的调整分开，没有明确表态的部分先留空。",
                "从结果中挑出说要延期的句子，在原文中找到那句话，顺着往下看下一位发言人是反对还是同意，别把提出意见的人当成最后拍板的人。",
                "把核对过的交付日期抄进项目进度表，把仍然存疑的情况留在备注里。再打开进度表检查一遍，确认原话所在的会议日期和交付日都找得到。",
            ],
            "result": "比如早先的讨论确定原定日期，下次会议中有人提出延后，主持人只说稍后再议。核对时看最后的承诺是不是明确包含了新的日期。要是助手把建议写成已确认，就把记录改回原来的时间，另加一条等待回复的备注，保留建议人和对应的原话。",
            "limits": "有些会议发言里没有明确提到具体日期，回头核对最后一次讨论。如果发言人只说考虑改期，还要看后面有没有明确确认。看到助手列出的交付时间有出入，就按原文逐条对照，标出仍需确认的事项。如果两份文件被助手弄反了，先检查开头写的日期，再确认笔记里有没有夹着上一场的引用。把引用和正式结论分别标出来，再用刚才的问题查一次。",
        }
        env = {
            "OPENAI_BASE_URL": "https://example.org/v1",
            "OPENAI_MODEL": "demo",
            "OPENAI_API_KEY": "secret-value",
        }
        with patch.dict(os.environ, env), patch.object(write, "build_opener") as opener:

            def respond(data, **options):
                record = {"choices": [{"message": {"content": json.dumps(data)}}]}
                opener.return_value.open.return_value = io.BytesIO(json.dumps(record).encode())
                return write.model_copy(facts, "", **options)

            self.assertIsNone(respond(answer | {"steps": answer["steps"][:1]})[0])
            self.assertIsNone(respond(answer | {"install": "点安装。"})[0])
            self.assertIsNone(
                respond(
                    answer
                    | {
                        "lead": "可以处理多次会议的交付记录，定位对话内容，找到提出意见的同事，查清最后的承诺和开会时间。"
                    }
                )[0]
            )
            revisions = []
            flawed = answer | {"lead": answer["lead"] + "数据不离开本机。"}
            copy, reason = respond(flawed, revisions=revisions)
            self.assertIsNone(copy)
            self.assertIn("承诺", reason)
            self.assertNotIn(flawed["lead"], reason)
            self.assertIsNotNone(respond(answer, retry=reason, revisions=revisions)[0])
            messages = json.loads(opener.return_value.open.call_args.args[0].data)["messages"]
            self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "user"])
            self.assertEqual(json.loads(messages[2]["content"]), flawed)
            self.assertIn(reason, messages[3]["content"])
            self.assertNotIn("secret-value", json.dumps(messages))
            history = []
            bad, reason = respond(answer | {"steps": ["准备材料", "点开", "导入"]}, revisions=history)
            self.assertIsNone(bad)
            detail = [
                *answer["steps"],
                "把调整前后的记录分开保存。再核对一次发言人、交付时间和原话，后面再有变更时就能按日期找到对应的记录。",
            ]
            repaired, status = respond(
                dict(zip(write.WALKTHROUGH, detail, strict=True)) | {"lead": "勿替换导语"},
                retry=reason,
                revisions=history,
            )
            self.assertIsNotNone(repaired, status)
            self.assertEqual(repaired["steps"], detail)
            self.assertEqual(repaired["lead"], answer["lead"])
            partial = answer.copy()
            result = partial.pop("result")
            history = []
            self.assertIsNone(respond(partial, revisions=history)[0])
            fixed, status = respond({"result": result}, retry="缺少 result", revisions=history)
            self.assertIsNotNone(fixed, status)
            payload = json.loads(opener.return_value.open.call_args.args[0].data)
            self.assertEqual(payload["response_format"]["json_schema"]["schema"]["required"], ["result"])
            self.assertEqual(fixed["steps"], answer["steps"])
            self.assertEqual(fixed["result"], result)
            copy, msg = respond(answer)
            long_steps = [
                step + "。".join(["保留当时的记录，核对发言人与日期"] * 9) + "。" for step in answer["steps"]
            ]
            self.assertGreater(len("".join(long_steps)), 900)
            expanded, msg_expanded = respond(
                answer | {"steps": long_steps, "install": ["创建项目后，", answer["install"]]}
            )
            self.assertIsNotNone(expanded, msg_expanded)
            self.assertIsNone(
                respond(answer | {"steps": [*long_steps[:-1], long_steps[-1] + "运行器为 ARM64。"]})[0]
            )
            self.assertIsNone(
                respond(answer | {"steps": [*long_steps[:-1], long_steps[-1] + "共计 99321 条。"]})[0]
            )
            self.assertIsNotNone(copy, msg)
            _, raw = write.render(DAY, "ai", facts, copy, "模型中文稿")
            public = publish.public(raw, DAY, "ai", facts["id"])
            self.assertIn("3. 请助手", public)
            self.assertEqual(public.count("\n## "), 5)
            self.assertLess(public.index("跟平时用的工具比"), public.index("下载、安装"))
            self.assertLess(public.index("下载、安装"), public.index("3. 请助手"))
            self.assertIn("/releases/tag/v1.0", public)

    def test_single_result_cannot_prove_feature_was_used(self):
        step = "检查听写结果中名字的拼写。如果拼写正确，说明读屏功能生效了。再关闭开关做一次对照。"
        self.assertEqual(practical.checked_step(step), "检查听写结果中名字的拼写。再关闭开关做一次对照。")
        self.assertEqual(practical.checked_step("这并不说明功能生效。"), "这并不说明功能生效。")

    def test_do_not_promise_success_or_skip_verification(self):
        for sentence in ("拼写正确就说明读屏生效。", "重新试一次即可修正。", "复制到表格后无需核对。"):
            copy = {
                "title": "试用软件",
                "lead": "输入有误。",
                "summary": "识别文字",
                "sections": [["核对", sentence]],
            }
            with self.assertRaisesRegex(ValueError, "Overclaim"):
                practical.check_depth(copy, {"story": "app"})

    def test_new_user_feature_takes_priority_over_driver_changes(self):
        radar = sources.Radar(DAY)
        release = {
            "published_at": DAY,
            "tag_name": "v2.1",
            "body": "Windows transcribe with a CPU when no GPU is detected.\nRead text from screen with local OCR and include it as dictation context.",
        }
        with patch.object(radar, "get", return_value=release):
            result = apps.live_release(radar, (1, {"full_name": "demo/test", "id": 123}))[1]
            self.assertIn("local OCR", result["release"])
            self.assertNotIn("GPU", result["release"])

    def test_only_linked_feature_and_verified_buttons(self):
        radar = sources.Radar(DAY)
        app = {
            "story": "app",
            "name": "Sample",
            "repo": "org/sample",
            "refs": ["33", "34"],
            "release": "read text from screen using OCR on a focused window for dictation context",
        }
        raw = "Hold down the shortcut to dictate.\n" * 7 + "Click Capture window to capture the full screen."
        with patch.object(
            radar,
            "get",
            side_effect=[
                {"number": 33, "merged_at": DAY, "body": "Enable the OCR feature in Labs, off by default."},
                {"number": 34, "merged_at": None, "body": "Click Capture window to select the screen."},
            ],
        ):
            app["guide"] = apps.usage(radar, app, raw)
        self.assertEqual(app["references"], ["33"])
        self.assertIn("Labs", app["guide"])
        self.assertNotIn("Capture window", app["guide"])
        with self.assertRaisesRegex(ValueError, "Unknown control"):
            practical.check_depth(
                {
                    "title": "屏幕听写",
                    "summary": "从屏幕获取上下文",
                    "lead": "使用听写。",
                    "sections": [["标题", "点击 Capture window 按钮。"]],
                },
                app,
            )

    def test_two_distinct_guides_skip_cli_probes(self):
        guides = [{"id": f"ai:app-{i}", "story": "app", "repo": f"org/notes{i}"} for i in (5, 9)]
        with patch.object(apps, "guides", return_value=iter(guides)):
            first, second = apps.choose(None, [])
        self.assertEqual(first["id"], "ai:app-5")
        self.assertEqual(second["id"], "tool:app-9")
        self.assertTrue(apps.seen(second["repo"], "9", {"tool:app-9"}, ""))
        with patch.object(experiment, "probe") as probe:
            data = {"subjects": {"tool": second}, "issues": []}
            experiment.run(data)
            probe.assert_not_called()
            self.assertNotIn("trial", second)
            data = {"subjects": {"tool": {"name": "demo/unavailable"}}, "issues": []}
            probe.side_effect = ValueError("bad run")
            experiment.run(data)
            self.assertNotIn("tool", data["subjects"])
            self.assertTrue(data["issues"])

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
