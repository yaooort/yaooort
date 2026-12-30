---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "tool:app-1444179327"
oortCategory: "tool"
title: "Botark 多智能体协作与消息同步"
subtitle: "Botark 是一款桌面端多智能体工作区，支持 macOS、Windows 和 Linux。它能将 Grok、ChatGPT 等多个 AI 助手整合在同一界面，通过协作房间实现多智能体并行处理任务，并提供消息时间戳、跳转最新及本地记忆管理功能。"
description: "Botark 是一款桌面端多智能体工作区，支持 macOS、Windows 和 Linux。它能将 Grok、ChatGPT 等多个 AI 助手整合在同一界面，通过协作房间实现多智能体并行处理任务，并提供消息时间戳、跳转最新及本地记忆管理功能。"
author: "Oort"
date: "2026-12-30"
slug: "tool-botark"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "botark"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/30/tool-botark/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-30/botark-e572c0eab00145cc.png"}], ["meta", {"property": "og:image:alt", "content": "botark 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "Botark 多智能体协作与消息同步"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/30/tool-botark/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-30/botark-e572c0eab00145cc.png"}], ["meta", {"name": "twitter:image:alt", "content": "botark 软件界面"}], ["meta", {"name": "twitter:title", "content": "Botark 多智能体协作与消息同步"}], ["meta", {"name": "twitter:description", "content": "Botark 是一款桌面端多智能体工作区，支持 macOS、Windows 和 Linux。它能将 Grok、ChatGPT 等多个 AI 助手整合在同一界面，通过协作房间实现多智能体并行处理任务，并提供消息时间戳、跳转最新及本地记忆管理功能。"}], ["meta", {"property": "og:description", "content": "Botark 是一款桌面端多智能体工作区，支持 macOS、Windows 和 Linux。它能将 Grok、ChatGPT 等多个 AI 助手整合在同一界面，通过协作房间实现多智能体并行处理任务，并提供消息时间戳、跳转最新及本地记忆管理功能。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-30/botark-e572c0eab00145cc.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"Botark 多智能体协作与消息同步\", \"description\": \"Botark 是一款桌面端多智能体工作区，支持 macOS、Windows 和 Linux。它能将 Grok、ChatGPT 等多个 AI 助手整合在同一界面，通过协作房间实现多智能体并行处理任务，并提供消息时间戳、跳转最新及本地记忆管理功能。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/30/tool-botark/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/30/tool-botark/\", \"datePublished\": \"2026-12-30\", \"dateModified\": \"2026-12-30\", \"keywords\": [\"AI 应用\", \"开源软件\", \"botark\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-30/botark-e572c0eab00145cc.png"
oortImageHash: "e572c0eab00145cca56b6d6f34530e98b40c34fa6ef31f56e7ee8794294935d8"
---

日常工作中频繁切换多个 AI 网页或应用窗口，不仅占用屏幕空间，还难以追踪不同助手的回复进度。Botark 将这些助手整合到一个原生桌面应用中，支持在同一协作房间内让多个智能体同时工作，并自动记录消息时间戳和阅读状态，减少手动切换和核对的麻烦。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

与单独打开多个浏览器标签页或独立客户端相比，Botark 将 Grok Bot、ChatGPT Dot、Meta Muse 等助手集中在一个工作区。

在需要多智能体协作时，例如让一个助手起草、另一个助手审查，传统方法需要手动复制粘贴上下文，而 Botark 的协作房间允许智能体共享上下文并自动同步状态。不过，如果只需快速询问单一助手且无需保留复杂上下文，直接使用网页版可能更轻便，因为 Botark 需要安装并配置本地环境。

## 2. 下载、安装和首次设置

[botark v0.31.0 下载与版本说明](https://github.com/qybaihe/botark/releases/tag/v0.31.0)

访问官网下载对应系统的安装包，macOS 用户选择 DMG 文件，Windows 用户选择 EXE 文件，Linux 用户选择 DEB 或 AppImage。

双击安装包，macOS 用户需将应用拖入应用程序文件夹，Windows 用户按向导完成安装。首次启动时，若系统提示安全警告，请确认来源为官网后允许运行。应用启动后，在设置中登录或导入各 AI 助手的账号，确保侧边栏显示已连接的助手列表，即表示准备就绪。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/qybaihe/botark/tree/v0.31.0#readme) · [README](https://github.com/qybaihe/botark/blob/v0.31.0/docs/peer-sync/README.md)

![botark 软件界面](/img/in-post/2026-12-30/botark-e572c0eab00145cc.png)

*图片来自 [botark v0.31.0 项目文档](https://github.com/qybaihe/botark/blob/v0.31.0/docs/assets/android-chat.png)。*

1. 准备一段需要多角色协作的文本，例如一份项目简报，包含背景、目标和约束条件。在 Botark 侧边栏点击加号或按快捷键新建协作房间，选择需要参与的智能体，如 Grok Bot 和 ChatGPT Dot，设定房间名称为「项目简报协作」。

2. 在房间输入框中粘贴准备好的项目简报，使用斜杠命令触发预设模板或直接输入指令，要求第一个智能体根据简报生成初步方案。发送后，界面会显示该智能体正在处理的状态，其他智能体处于等待状态。

3. 当第一个智能体完成回复后，在输入框中引用该回复，要求第二个智能体进行审查并提出修改建议。此时，房间内的 Goal & Task 条会更新，显示第二个智能体正在工作，第一个智能体已完成任务。

4. 观察界面底部的跳转按钮，若新消息到达且你未滚动到底部，按钮会显示新消息数量。点击按钮可快速回到最新消息，同时消息旁会显示本地化时间戳，方便核对回复顺序。

5. 在右侧检查器中查看房间记忆，确认关键决策和摘要已自动记录。若需要调整上下文，可在记忆面板中查看或编辑固定笔记，确保后续对话基于正确的背景信息。

6. 协作完成后，点击导出按钮，选择 Markdown 格式保存整个房间的对话记录。文件将包含所有智能体的回复、时间戳及最终结论，便于后续归档或分享。

## 4. 怎么检查结果

检查导出的 Markdown 文件，确认包含所有智能体的完整对话、时间戳及最终结论。

核对房间记忆中的摘要是否准确反映了关键决策。若发现某条消息缺少时间戳，可能是旧消息或未同步的遗留数据，需重新同步或手动标注。

## 5. 遇到问题先查哪里

若智能体未正确响应，检查是否因上下文过长导致记忆溢出，可在设置中调整提示预算或清理房间记忆。若消息时间戳显示异常，确认系统时间设置正确，或检查是否因网络延迟导致同步失败，可尝试重启应用或重新连接账号。

---

> **广告 · 自家服务**　想在自己的工具里使用大模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
