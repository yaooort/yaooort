---
layout: "Post"
headerImage: "/img/home-bg/7.jpeg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "ai:app-1459921301"
oortCategory: "ai"
title: "SubCast 为 YouTube 视频生成双语字幕"
subtitle: "SubCast 是一款桌面应用，能为海外播客和 YouTube 视频生成双语字幕。它支持本地存储和自定义 AI 模型，适合需要对照原文精读或快速理解外语内容的用户，操作直观且无需编程基础。"
description: "SubCast 是一款桌面应用，能为海外播客和 YouTube 视频生成双语字幕。它支持本地存储和自定义 AI 模型，适合需要对照原文精读或快速理解外语内容的用户，操作直观且无需编程基础。"
author: "Oort"
date: "2026-12-30"
slug: "ai-subcast"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "subcast"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/30/ai-subcast/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-30/subcast-f638637036ec34b8.webp"}], ["meta", {"property": "og:image:alt", "content": "subcast 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "SubCast 为 YouTube 视频生成双语字幕"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/30/ai-subcast/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-30/subcast-f638637036ec34b8.webp"}], ["meta", {"name": "twitter:image:alt", "content": "subcast 软件界面"}], ["meta", {"name": "twitter:title", "content": "SubCast 为 YouTube 视频生成双语字幕"}], ["meta", {"name": "twitter:description", "content": "SubCast 是一款桌面应用，能为海外播客和 YouTube 视频生成双语字幕。它支持本地存储和自定义 AI 模型，适合需要对照原文精读或快速理解外语内容的用户，操作直观且无需编程基础。"}], ["meta", {"property": "og:description", "content": "SubCast 是一款桌面应用，能为海外播客和 YouTube 视频生成双语字幕。它支持本地存储和自定义 AI 模型，适合需要对照原文精读或快速理解外语内容的用户，操作直观且无需编程基础。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-30/subcast-f638637036ec34b8.webp\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"SubCast 为 YouTube 视频生成双语字幕\", \"description\": \"SubCast 是一款桌面应用，能为海外播客和 YouTube 视频生成双语字幕。它支持本地存储和自定义 AI 模型，适合需要对照原文精读或快速理解外语内容的用户，操作直观且无需编程基础。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/30/ai-subcast/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/30/ai-subcast/\", \"datePublished\": \"2026-12-30\", \"dateModified\": \"2026-12-30\", \"keywords\": [\"AI 应用\", \"开源软件\", \"subcast\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-30/subcast-f638637036ec34b8.webp"
oortImageHash: "f638637036ec34b82088aec167cc65169eed62f7004d809ebf56a5bf9fd615ed"
---

SubCast 是一款专门处理海外播客和 YouTube 视频的桌面软件，核心功能是把外语音频转成带时间轴的双语字幕。平时听两小时的英文播客，要么听不懂，要么得反复暂停查词，效率很低。用 SubCast 可以直接生成中文对照字幕，还能针对内容提问，把被动听变成主动查。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

以前处理长视频字幕，通常得先下载音频，再找在线工具转写，最后手动翻译或校对，步骤繁琐且容易出错。

SubCast 把下载、转写、翻译和问答整合在一个界面里，省去了在不同工具间切换和手动合并字幕的麻烦。不过，如果你只需要偶尔看一个短视频，且对翻译精度要求不高，浏览器插件或在线工具可能更轻便。SubCast 的优势在于处理长内容时的稳定性，以及基于全文的 AI 问答能力，适合需要深度理解或反复查阅的场景。

## 2. 下载、安装和首次设置

[subcast v0.3.29 下载与版本说明](https://github.com/joeseesun/subcast/releases/tag/v0.3.29)

Windows 用户去官网下载 SubCast-windows-setup.exe 安装包。

macOS 用户根据芯片类型选择：Apple 芯片下载 SubCast-mac-apple-silicon.dmg，Intel 芯片下载 SubCast-mac-intel.dmg。Windows 首次运行若被 SmartScreen 拦截，点「更多信息」再选「仍要运行」。macOS 安装包已签名，双击即可打开。安装完成后，软件会自动检查更新。首次启动时，若需使用 AI 功能，需在设置中配置模型服务，推荐 DeepSeek 或 OpenAI 兼容接口，密钥保存在系统钥匙串中。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/joeseesun/subcast/tree/v0.3.29#readme)

![subcast 软件界面](/img/in-post/2026-12-30/subcast-f638637036ec34b8.webp)

*图片来自 [subcast v0.3.29 项目文档](https://github.com/joeseesun/subcast/blob/v0.3.29/docs/assets/home.webp)。*

1. 准备一段十分钟左右的英文访谈视频链接，确保音频清晰无杂音。在浏览器中打开该视频页面，确认视频能正常播放且无广告干扰。将视频链接复制到剪贴板备用，同时确认本机已安装 SubCast 软件并处于启动状态。检查网络连接正常，以便后续下载视频音频和调用模型服务。

2. 在 SubCast 主界面左上角找到「添加视频」按钮并点击。在弹出的输入框中粘贴刚才复制的视频链接，然后按回车键确认。软件会自动解析视频信息并显示标题、时长和封面图。等待解析完成，界面会出现「开始处理」或「生成字幕」的操作选项。

3. 在设置面板中选择「双语字幕」模式，确保中文和英文均被勾选。选择「DeepSeek」作为翻译模型，因其性价比高且支持长文本。核对模型密钥已正确保存，若未配置需先前往设置页填入 API Key。确认输出格式为「SRT」或「VTT」，以便后续在播放器中加载使用。

4. 点击「开始处理」按钮，软件将下载音频并调用语音识别引擎。进度条会显示当前处理阶段，如「下载中」「识别中」「翻译中」。等待处理完成，界面会提示「字幕生成成功」并显示字幕预览。若视频较长，处理时间可能需数分钟，期间请勿关闭软件窗口。

5. 在预览窗口中随机点击几句字幕，检查中英文是否逐句对应且时间轴准确。若发现某句翻译生硬或专有名词错误，点击该句旁的「编辑」按钮进行修改。修改后点击「保存」，软件会自动更新字幕文件并重新同步时间轴。重复此步骤直至所有关键句翻译准确无误，确保内容可读性。

6. 点击「导出字幕」按钮，选择保存路径和文件格式，如「SRT」。在文件管理器中打开导出的字幕文件，用文本编辑器查看内容完整性。将字幕文件与视频文件放在同一目录，用支持字幕的播放器打开视频。播放视频并开启字幕，确认中英文字幕能随音频同步显示且无错位。

## 4. 怎么检查结果

用刚才的十分钟访谈视频检查，打开字幕文件应能看到中英文逐句对应，且时间轴与音频同步。

点击字幕中的某句话，音频应准确跳转到该句开始处。若发现某句翻译不通顺，可点击该句旁的「编辑」按钮手动修改，修改后的内容会同步更新到导出文件中。注意检查专有名词是否被错误翻译，这是常见疏漏点。

## 5. 遇到问题先查哪里

若视频过长或网络不稳定，转写可能中断，此时可在任务列表中点击「重试」，软件会从断点继续。

若 AI 翻译结果偏差大，可在设置中切换模型服务，例如从默认模型切换到 DeepSeek 或 Claude，重新生成翻译部分，无需重新转写音频。

---

> **广告 · 自家服务**　不想在本地常驻模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
