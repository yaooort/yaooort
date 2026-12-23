---
layout: "Post"
headerImage: "/img/home-bg/7.jpeg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "ai:app-1496974666"
oortCategory: "ai"
title: "Opensky 用语音或文字操控桌面完成任务"
subtitle: "Opensky 是开源桌面控制工具，支持 macOS、Windows 和 Linux，可用 ChatGPT、Gemini Live 或离线 Ollama 配合 Whisper，通过语音和文字指挥电脑操作。"
description: "Opensky 是开源桌面控制工具，支持 macOS、Windows 和 Linux，可用 ChatGPT、Gemini Live 或离线 Ollama 配合 Whisper，通过语音和文字指挥电脑操作。"
author: "Oort"
date: "2026-12-23"
slug: "ai-opensky"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "opensky", "桌面控制"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/23/ai-opensky/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-23/opensky-3024414e318b8733.jpg"}], ["meta", {"property": "og:image:alt", "content": "opensky 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "Opensky 用语音或文字操控桌面完成任务"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/23/ai-opensky/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-23/opensky-3024414e318b8733.jpg"}], ["meta", {"name": "twitter:image:alt", "content": "opensky 软件界面"}], ["meta", {"name": "twitter:title", "content": "Opensky 用语音或文字操控桌面完成任务"}], ["meta", {"name": "twitter:description", "content": "Opensky 是开源桌面控制工具，支持 macOS、Windows 和 Linux，可用 ChatGPT、Gemini Live 或离线 Ollama 配合 Whisper，通过语音和文字指挥电脑操作。"}], ["meta", {"property": "og:description", "content": "Opensky 是开源桌面控制工具，支持 macOS、Windows 和 Linux，可用 ChatGPT、Gemini Live 或离线 Ollama 配合 Whisper，通过语音和文字指挥电脑操作。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-23/opensky-3024414e318b8733.jpg\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"Opensky 用语音或文字操控桌面完成任务\", \"description\": \"Opensky 是开源桌面控制工具，支持 macOS、Windows 和 Linux，可用 ChatGPT、Gemini Live 或离线 Ollama 配合 Whisper，通过语音和文字指挥电脑操作。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/23/ai-opensky/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/23/ai-opensky/\", \"datePublished\": \"2026-12-23\", \"dateModified\": \"2026-12-23\", \"keywords\": [\"AI 应用\", \"开源软件\", \"opensky\", \"桌面控制\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-23/opensky-3024414e318b8733.jpg"
oortImageHash: "3024414e318b8733b97e36a3fb3222689720b9968422b9cb0f393cf70eaebbfa"
---

日常在电脑上找文件、点按钮、填表单，来回手动操作容易漏步骤。Opensky 能用语音或文字描述任务，让它在当前窗口里帮你找到控件并完成点击、输入。首次打开会引导你授权麦克风、选择 AI 模型，之后按快捷键就能直接用。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

和同样能操控桌面的工具放在一起看，Opensky 的取舍主要在两点。

第一，它的安装和首次配置把权限申请、麦克风测试、模型选择合并成一套流程，不需要先去系统设置里逐个找开关。第二，语音转文字默认留在本机完成，只有开启实时对话时才把音频发给所选 AI。如果你只需要离线用、不想让声音离开电脑，Opensky 在 Mac 和 Windows 上开箱就有本地语音识别。Linux 上要自己加装 Whisper，或者选一个能听懂声音的 AI 来接收音频，多一步配置。

## 2. 下载、安装和首次设置

[opensky v0.9.10 下载与版本说明](https://github.com/saadkamal/opensky/releases/tag/v0.9.10)

Opensky 提供 Linux AppImage、macOS DMG 和 Windows EXE 三种安装包。

Mac 和 Windows 的下载包经过签名，Apple 还对 Mac 应用做了公证。安装完成后首次启动会进入引导流程：申请麦克风权限、让你选 AI 模型、开启电脑所需的系统许可，最后带你练习三条短指令。Mac 和 Windows 自带语音功能，设置会直接测试麦克风。Linux 需要自己装 Whisper。用 GNOME Wayland 的用户要按文档配置桌面门户，并批准弹出的权限对话框。引导跑完、练习指令有响应就算准备就绪。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/saadkamal/opensky/tree/v0.9.10#readme) · [SCREENS](https://github.com/saadkamal/opensky/blob/v0.9.10/design/SCREENS.md)

![opensky 软件界面](/img/in-post/2026-12-23/opensky-3024414e318b8733.jpg)

*图片来自 [opensky v0.9.10 项目文档](https://github.com/saadkamal/opensky/blob/v0.9.10/design/screens/linux-voice.jpg)。*

1. 打开一个浏览器窗口，加载任意网页，比如一篇商品评测页面，里面至少有按钮和链接可以让 Opensky 操作。按 Ctrl + Space 唤出指令栏，Mac 上按 Control + Space。如果另一个程序占了快捷键，到 Settings → Shortcut 里换一个。

2. 指令栏出现后，如果没有在监听状态，点一下麦克风图标开始收音。也可以直接在栏里打字输入指令。把鼠标移到指令栏上会显示 Settings 按钮，拖拽可以移动位置。

3. 在 Settings → Voice 里确认声音去向。默认语音在本机转成文字，不上传。如果接了 ChatGPT 或 Gemini Live，音频会发给对应 AI。在 Settings → AI 里可以随时切换模型，不用退出应用。

4. 回到指令栏，输入「pull up the reviews」或对着麦克风说同样的内容。Opensky 会识别当前窗口的控件，找到匹配项后给出预览，比如标注数字标签让你确认要点哪个元素。

5. 在 macOS、Windows 或 X11 上，输入「show numbers」可以给当前窗口的控件标上数字。想点哪个就说对应数字，比如「click 2」。系统会先显示预览画面，确认无误后再执行操作。

6. 如果任务涉及付费或删除文件这类有风险的动作，Opensky 会先说明内容再等你用鼠标或键盘确认。完成后回到桌面或目标窗口，检查结果是否符合预期。不需要额外保存，操作直接生效在当前应用里。

## 4. 怎么检查结果

以评测页面为例：输入「pull up the reviews」后，Opensky 应该定位到评论区或评测链接。

用「show numbers」标注控件再说数字点击，能验证它找到的位置是否正确。容易忽略的一点是：如果当前窗口没有目标元素，Opensky 可能匹配到错误页面，这时候先手动切到正确窗口再重新唤出指令栏。

## 5. 遇到问题先查哪里

第一个容易做错的地方是快捷键冲突。

如果 Ctrl + Space 被其他软件占用，按了没反应不会报错提示，需要去 Settings → Shortcut 看实际绑定的按键并手动更换。第二个是语音去向弄混：Settings → Voice 里默认是本机转文字，但一旦切到实时对话模式，声音就发给云端 AI。想退回纯本地处理，在同一个设置页关掉实时对话即可改回来。

---

> **广告 · 自家服务**　不想在本地常驻模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
