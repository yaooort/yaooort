---
layout: "Post"
headerImage: "/img/home-bg/7.jpeg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "ai:app-1347574896"
oortCategory: "ai"
title: "SnowAir 离线识别与翻译截图文字"
subtitle: "SnowAir 是一款 Windows 轻量工具，支持离线 OCR 识别与翻译。本文演示如何安装 Lite 版，配置离线插件，并识别一段横向小字截图，实现断网环境下的快速文字提取。"
description: "SnowAir 是一款 Windows 轻量工具，支持离线 OCR 识别与翻译。本文演示如何安装 Lite 版，配置离线插件，并识别一段横向小字截图，实现断网环境下的快速文字提取。"
author: "Oort"
date: "2026-12-28"
slug: "ai-snowair"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "SnowAir"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/28/ai-snowair/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-28/snowair-4f72cf9cea25292b.png"}], ["meta", {"property": "og:image:alt", "content": "SnowAir 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "SnowAir 离线识别与翻译截图文字"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/28/ai-snowair/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-28/snowair-4f72cf9cea25292b.png"}], ["meta", {"name": "twitter:image:alt", "content": "SnowAir 软件界面"}], ["meta", {"name": "twitter:title", "content": "SnowAir 离线识别与翻译截图文字"}], ["meta", {"name": "twitter:description", "content": "SnowAir 是一款 Windows 轻量工具，支持离线 OCR 识别与翻译。本文演示如何安装 Lite 版，配置离线插件，并识别一段横向小字截图，实现断网环境下的快速文字提取。"}], ["meta", {"property": "og:description", "content": "SnowAir 是一款 Windows 轻量工具，支持离线 OCR 识别与翻译。本文演示如何安装 Lite 版，配置离线插件，并识别一段横向小字截图，实现断网环境下的快速文字提取。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-28/snowair-4f72cf9cea25292b.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"SnowAir 离线识别与翻译截图文字\", \"description\": \"SnowAir 是一款 Windows 轻量工具，支持离线 OCR 识别与翻译。本文演示如何安装 Lite 版，配置离线插件，并识别一段横向小字截图，实现断网环境下的快速文字提取。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/28/ai-snowair/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/28/ai-snowair/\", \"datePublished\": \"2026-12-28\", \"dateModified\": \"2026-12-28\", \"keywords\": [\"AI 应用\", \"开源软件\", \"SnowAir\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-28/snowair-4f72cf9cea25292b.png"
oortImageHash: "4f72cf9cea25292bab442004e66a3e73022799586ec1e91b20ac8047602e7599"
---

SnowAir 是一款集截图、录屏、识别与翻译于一体的 Windows 效率工具。日常工作中常需从图片提取文字，若依赖在线服务，断网或隐私顾虑常成阻碍。SnowAir 支持离线引擎，无需联网即可识别与翻译，适合对数据敏感或网络不稳的场景。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

相比系统自带截图工具仅能截取画面，SnowAir 内置了识别与翻译功能，省去了截图后打开第三方软件上传、等待处理、再复制结果的繁琐步骤。

对于需要频繁处理图片文字的用户，SnowAir 将截取、识别、翻译整合在同一工具链中，操作更连贯。若仅需偶尔截取全屏且不涉及文字提取，系统自带工具更轻便。但面对小字、横向文本或需要即时翻译的场景，SnowAir 的离线识别能力能显著提升效率，且避免数据上传风险。

## 2. 下载、安装和首次设置

[SnowAir v0.1.35-lite 下载与版本说明](https://github.com/CM-idea/SnowAir/releases/tag/v0.1.35-lite)

SnowAir Lite 版适用于 Windows 10 1809 以上或 Windows 11 的 64 位系统。

前往 SnowAir Releases 页面，在 Assets 中下载 SnowAir-Lite.exe。这是一个单文件免安装程序，双击即可运行，无需传统安装向导。首次启动后，若需使用离线识别与翻译，需进入设置中心的「插件集成」选装离线 OCR 与离线翻译插件。插件下载完成后，在「功能设置」中启用对应功能。引擎采用用完即释放机制，不长期占用内存。确认插件状态显示为已启用，即可在无网络环境下使用识别与翻译功能。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/CM-idea/SnowAir/tree/v0.1.35-lite#readme)

![SnowAir 软件界面](/img/in-post/2026-12-28/snowair-4f72cf9cea25292b.png)

*图片来自 [SnowAir v0.1.35-lite 项目文档](https://github.com/CM-idea/SnowAir/blob/v0.1.35-lite/images/image-editor-v0.1.33.png)。*

1. 准备一张包含横向小字文本的截图，例如一段带有编号的英文说明或中文段落。确保文字清晰，背景对比度适中，以便识别引擎能准确捕捉细节。

2. 启动 SnowAir Lite 后，在系统托盘找到图标。若未设置单击执行，可先通过快捷键或菜单触发截图功能，框选包含目标文字的屏幕区域。

3. 截图完成后，界面会出现操作栏。点击识别或翻译图标，软件会自动调用已启用的离线引擎。若首次使用，系统可能会提示加载引擎，稍候片刻即可。

4. 识别结果会以文本框形式显示在屏幕上。对于横向小字，新版优化了识别准确率，文本框能更好地贴合文字边界，减少误识别或漏字情况。

5. 若需翻译，点击翻译按钮，识别出的文本会被自动翻译。新版优化了翻译布局，译文更自然，编号和段落结构保持整洁，便于直接复制使用。

6. 确认识别与翻译内容无误后，点击复制按钮将文本存入剪切板。关闭识别窗口，文本即可粘贴到文档、邮件或聊天软件中，完成提取任务。

## 4. 怎么检查结果

使用包含横向小字和编号的截图作为输入，SnowAir 应能准确识别出文字内容，且文本框边界贴合紧密。

翻译结果应保持原有段落结构，编号清晰，译文通顺。若识别结果出现乱码或漏字，检查截图清晰度或重新框选区域。若翻译格式混乱，确认是否启用了离线翻译插件。此过程无需联网，识别与翻译均在本地完成，结果直接显示在屏幕上供复制。

## 5. 遇到问题先查哪里

若识别结果不准确，首先检查截图是否模糊或文字过小，尝试重新截取更清晰的区域。

若翻译未生效，确认「功能设置」中离线翻译插件已启用，且插件已正确下载。若软件无响应，检查是否误触发了其他功能，或重启软件。若需调整识别语言，在设置中确认默认语言设置。若离线引擎加载失败，尝试重新下载插件或重启软件。若剪切板未更新，检查是否有其他软件占用剪切板，或手动点击复制按钮。

---

> **广告 · 自家服务**　不想在本地常驻模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
