---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "tool:app-1332781509"
oortCategory: "tool"
title: "Rakazo 搭建个人 AI 机器人并自动生成仪表盘"
subtitle: "Rakazo 是开源自托管的 AI 机器人大脑，用 Docker 部署后给每个机器人分配独立记忆和任务。本文以新建一个项目跟进仪表盘为例，从安装到创建第一个可用机器人走完全流程。"
description: "Rakazo 是开源自托管的 AI 机器人大脑，用 Docker 部署后给每个机器人分配独立记忆和任务。本文以新建一个项目跟进仪表盘为例，从安装到创建第一个可用机器人走完全流程。"
author: "Oort"
date: "2026-12-23"
slug: "tool-rakazo"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "rakazo"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/23/tool-rakazo/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-23/rakazo-e51330888f8d81e4.png"}], ["meta", {"property": "og:image:alt", "content": "rakazo 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "Rakazo 搭建个人 AI 机器人并自动生成仪表盘"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/23/tool-rakazo/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-23/rakazo-e51330888f8d81e4.png"}], ["meta", {"name": "twitter:image:alt", "content": "rakazo 软件界面"}], ["meta", {"name": "twitter:title", "content": "Rakazo 搭建个人 AI 机器人并自动生成仪表盘"}], ["meta", {"name": "twitter:description", "content": "Rakazo 是开源自托管的 AI 机器人大脑，用 Docker 部署后给每个机器人分配独立记忆和任务。本文以新建一个项目跟进仪表盘为例，从安装到创建第一个可用机器人走完全流程。"}], ["meta", {"property": "og:description", "content": "Rakazo 是开源自托管的 AI 机器人大脑，用 Docker 部署后给每个机器人分配独立记忆和任务。本文以新建一个项目跟进仪表盘为例，从安装到创建第一个可用机器人走完全流程。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-23/rakazo-e51330888f8d81e4.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"Rakazo 搭建个人 AI 机器人并自动生成仪表盘\", \"description\": \"Rakazo 是开源自托管的 AI 机器人大脑，用 Docker 部署后给每个机器人分配独立记忆和任务。本文以新建一个项目跟进仪表盘为例，从安装到创建第一个可用机器人走完全流程。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/23/tool-rakazo/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/23/tool-rakazo/\", \"datePublished\": \"2026-12-23\", \"dateModified\": \"2026-12-23\", \"keywords\": [\"AI 应用\", \"开源软件\", \"rakazo\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-23/rakazo-e51330888f8d81e4.png"
oortImageHash: "e51330888f8d81e4a48c61bb582b26a9c88a7363e1052fd58199450ab7815f80"
---

手上同时盯着项目进度、待办提醒和团队任务，想在本地跑一套 AI 机器人帮你整理信息并生成可交互的仪表盘。Rakazo 能把这件事做成一个带独立记忆的机器人，跑在自己的机器上，用 Docker 一条命令启动。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

Rakazo 定位是给每个 AI 机器人分配不同的职责，各自拥有记忆、定时任务和应用权限。

和直接用网页对话工具聊一次拿到文本相比，Rakazo 里的机器人能持续运行、生成可以全屏打开的仪表盘和文档，还能分享和追问。取舍在于：只想快速问一个问题时对话工具更轻，不需要先部署 Docker 和 Compose。需要机器人长期执行固定任务、维护上下文时，Rakazo 的自托管多机器人结构才体现优势。桌面端和网页端共享同一个后端实例，选哪一端取决于你是否习惯在浏览器里管理账号。

## 2. 下载、安装和首次设置

[rakazo v0.40.0 下载与版本说明](https://github.com/elie222/rakazo/releases/tag/v0.40.0)

Rakazo 需要 Docker Engine、Compose 插件、curl 和 OpenSSL 四项前置。

在 Linux 上用 root 执行安装脚本时，会自动帮你装好 Docker。脚本下载 Compose 文件、生成含随机密钥的 .env，然后启动 Rakazo 服务。macOS 和 Windows 分别提供 DMG 磁盘映像和 EXE 安装包，Linux 另有 AppImage。首次打开桌面端时选择「Existing instance」，填入服务地址即可连接已部署的后端。进入网页后先创建账号、连接模型、再创建机器人，之后就能下发任务。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/elie222/rakazo/tree/v0.40.0#readme)

![rakazo 软件界面](/img/in-post/2026-12-23/rakazo-e51330888f8d81e4.png)

*图片来自 [rakazo v0.40.0 项目文档](https://github.com/elie222/rakazo/blob/v0.40.0/docs/screenshots/readme/computer.png)。*

1. 准备一台能运行 Docker 的机器，Linux 需 root 权限或已安装好 Docker Engine、Compose 插件。macOS 和 Windows 桌面端可连接远程实例，不限本机部署。

2. 在终端执行安装脚本下载 Compose 文件和镜像，自动生成 .env 并写入随机密钥。Linux root 身份下脚本会同时安装 Docker。启动后终端打印访问地址。

3. 打开终端打印的地址或桌面端填入该地址，进入注册页面创建账号。登录后在模型设置里选择你要接入的大语言模型并完成连接测试。

4. 进入机器人管理页面，新建一个机器人，给它命名和明确职责描述，比如「整理本周项目待办并生成仪表盘」。为其分配所需的记忆权限和沙箱环境。

5. 向该机器人发送任务指令，例如「汇总当前所有待办并按优先级排列」。机器人会调用记忆和模型生成结构化输出，在仪表盘界面可全屏打开查看结果。

6. 检查生成的仪表盘内容是否包含全部待办项，确认后通过分享功能导出链接或直接全屏展示给团队成员查阅。

## 4. 怎么检查结果

回到你输入的待办列表，核对仪表盘里是否逐条出现且优先级排序正确。

容易忽略的一点：机器人的记忆只保留在它自己的沙箱里，如果你误建了两个同类机器人，它们的上下文互不相通，需要手动合并或删掉多余的那个。

## 5. 遇到问题先查哪里

第一处容易出错是连接模型时选错提供商，.env 里的密钥只对应当前配置的模型，换一个就要重新测试。

第二处是沙箱环境一旦在创建机器人时选定就绑定到该机器人，材料中提到可在 Settings 的语言选项调整界面语言，但未提及事后切换沙箱的入口。

---

> **广告 · 自家服务**　想在自己的工具里使用大模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
