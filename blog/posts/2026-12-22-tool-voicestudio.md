---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "tool:app-1206390571"
oortCategory: "tool"
title: "VoiceStudio 把录屏配音按中文字幕逐句生成"
subtitle: "用 VoiceStudio 导入视频和现成中文 SRT，按字幕分句生成配音。改过某句后只重做需要重新生成的部分，不用整段从头配。"
description: "用 VoiceStudio 导入视频和现成中文 SRT，按字幕分句生成配音。改过某句后只重做需要重新生成的部分，不用整段从头配。"
author: "Oort"
date: "2026-12-22"
slug: "tool-voicestudio"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "VoiceStudio", "视频配音"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/22/tool-voicestudio/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-22/voicestudio-08781b3be7106548.webp"}], ["meta", {"property": "og:image:alt", "content": "VoiceStudio 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "VoiceStudio 把录屏配音按中文字幕逐句生成"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/22/tool-voicestudio/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-22/voicestudio-08781b3be7106548.webp"}], ["meta", {"name": "twitter:image:alt", "content": "VoiceStudio 软件界面"}], ["meta", {"name": "twitter:title", "content": "VoiceStudio 把录屏配音按中文字幕逐句生成"}], ["meta", {"name": "twitter:description", "content": "用 VoiceStudio 导入视频和现成中文 SRT，按字幕分句生成配音。改过某句后只重做需要重新生成的部分，不用整段从头配。"}], ["meta", {"property": "og:description", "content": "用 VoiceStudio 导入视频和现成中文 SRT，按字幕分句生成配音。改过某句后只重做需要重新生成的部分，不用整段从头配。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-22/voicestudio-08781b3be7106548.webp\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"VoiceStudio 把录屏配音按中文字幕逐句生成\", \"description\": \"用 VoiceStudio 导入视频和现成中文 SRT，按字幕分句生成配音。改过某句后只重做需要重新生成的部分，不用整段从头配。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/22/tool-voicestudio/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/22/tool-voicestudio/\", \"datePublished\": \"2026-12-22\", \"dateModified\": \"2026-12-22\", \"keywords\": [\"AI 应用\", \"开源软件\", \"VoiceStudio\", \"视频配音\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-22/voicestudio-08781b3be7106548.webp"
oortImageHash: "08781b3be7106548b1f6b60310b0bd60429b4ab27a7573832cea2d01728d7f52"
---

自己录了一段英文软件教程，译文已经写好了，现在要把它变成中文配音。一段视频里好几句话分别要对上画面时间，逐句手动录音再对轴很费时间。VoiceStudio 直接导入视频和中文字幕文件，按字幕逐句生成配音，改动某一句时也不用整段重来。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

对照阅读 · [ElevenLabs Dubbing](https://elevenlabs.io/docs/eleven-creative/products/dubbing)

ElevenLabs Dubbing 在浏览器里上传音视频就能配音，也能编辑译文。

VoiceStudio 用 Translated SRT 入口导入现成的字幕文件，目标句已经翻译好时直接加载自己的译文，不需要在工具里重新听写或再译一遍。改动某一句后选 Regenerate changed，先看计划里哪些句子会新生成、哪些能复用，确认范围后再执行，比整段重做更容易控制改动量。VoiceStudio 在苹果芯片 Mac 上本地配音，生成过程不经过网络。ElevenLabs Dubbing 走在线服务。句子的译文已经定稿、只想调整个别措辞时，先改字幕再重新生成变更句更直接。

## 2. 下载、安装和首次设置

[VoiceStudio v0.6.1 下载与版本说明](https://github.com/debpalash/VoiceStudio/releases/tag/v0.6.1)

VoiceStudio 支持苹果芯片 Mac（macOS 13.3 起）、Windows、安卓和 Linux。

Mac 用 DMG，拖进应用程序文件夹即可。首次打开需要联网下载语音模型，本地大约预留 10 GB 空间。Intel Mac 只能连接另一台机器来打开界面，配音运算不在本机完成。配置好之后创建项目时导入视频和字幕文件就行，不需要额外设置音频设备或格式。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/debpalash/VoiceStudio/tree/v0.6.1#readme) · [功能说明 4756](https://github.com/debpalash/VoiceStudio/pull/4756) · [导出设置](https://github.com/debpalash/VoiceStudio/blob/v0.6.1/docs/dubbing/export.md) · [macos](https://github.com/debpalash/VoiceStudio/blob/v0.6.1/docs/install/macos.md) · [electron-dubbing](https://github.com/debpalash/VoiceStudio/blob/v0.6.1/docs/electron-dubbing.md)

| 手里的字幕文件 | 导入位置 |
| --- | --- |
| 已经译好的中文字幕，这次用这一份 | Translated SRT |
| 和这段录屏里英文原声对应的英文字幕 | Original SRT |

![VoiceStudio 软件界面](/img/in-post/2026-12-22/voicestudio-08781b3be7106548.webp)

*图片来自 [VoiceStudio v0.6.1 项目文档](https://github.com/debpalash/VoiceStudio/blob/v0.6.1/docs/media/electron/dubbing.webp)。*

1. 找一段自己录的软件教程，准备好和录屏时间对应的中文 SRT。比如录屏里有四句英文解说，第三句的译文是「请移动鼠标并点击右上角的保存按钮」。先把这句留着，听过第一版再决定怎么改。

2. 打开 Dubbing，点 New project，把录屏拖进窗口。手里的字幕已经译成中文，选 Translated SRT 导入这份文件，目标语言选中文。这样就能直接用自己的译文，省去重新听写和翻译。

3. 点 Prepare project。准备好以后，在 Cast 里给解说选一个已经保存、自己有权使用的音色。打开 Review generation，逐句看一遍文字和分配的声音，再点 Start generation。

4. 生成完到 Preview 试听，专门听一下说到「保存」时，画面上那个按钮还在不在。要是窗口已经关了，旁白还在念「右上角」，就回到 Transcript 找到这句，改成「点右上角保存」。

5. 先别动语速和风格，选 Regenerate changed 看本次计划。确认哪几句会重新生成、哪几句能复用，再点 Start generation。听一下改过的这句和紧接着的下一句，中间不要互相挤占时间。

6. 点 Export，选 MP4，把 Default Track 设为中文，在保存对话框里选好位置。保存后关掉预览窗口，用平时看视频的播放器打开成片，从点保存之前开始放一遍。

## 4. 怎么检查结果

导出一段 MP4 后用播放器打开，到音轨列表里切到中文。

注意听第三句「点右上角保存」里的两个关键词，确认它们出现在画面中对应按钮和动作之前。改过字幕再 Regenerate changed 时，留意计划里新生成和可复用的数量，确认改动范围符合预期后再点 Start generation。

## 5. 遇到问题先查哪里

成片打开后如果播放器先播英文而不是中文，回到导出设置检查 Default Track 是否选了中文。

Default Track 只决定播放器优先播哪条音轨，文件本身可以同时保留原声和中文配音。如果播放器音轨列表里找不到中文选项，回 Preview 试听一下该句配音是否已经生成完毕。先确认配音存在再去播放器排查，不要直接猜字幕选错会带来什么后果。

---

> **广告 · 自家服务**　想在自己的工具里使用大模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
