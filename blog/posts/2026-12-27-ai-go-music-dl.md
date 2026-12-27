---
layout: "Post"
headerImage: "/img/home-bg/7.jpeg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "ai:app-1136941149"
oortCategory: "ai"
title: "go-music-dl 下载无损音乐并同步到 WebDAV"
subtitle: "使用 go-music-dl 从网易云或 QQ 音乐搜索并下载无损音质歌曲，自动保存歌词与封面，并通过 WebDAV 协议将文件同步至云端存储，适合需要批量整理本地音乐库的用户。"
description: "使用 go-music-dl 从网易云或 QQ 音乐搜索并下载无损音质歌曲，自动保存歌词与封面，并通过 WebDAV 协议将文件同步至云端存储，适合需要批量整理本地音乐库的用户。"
author: "Oort"
date: "2026-12-27"
slug: "ai-go-music-dl"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "go-music-dl"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/27/ai-go-music-dl/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-27/go-music-dl-deba23c3d8dac004.png"}], ["meta", {"property": "og:image:alt", "content": "go-music-dl 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "go-music-dl 下载无损音乐并同步到 WebDAV"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/27/ai-go-music-dl/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-27/go-music-dl-deba23c3d8dac004.png"}], ["meta", {"name": "twitter:image:alt", "content": "go-music-dl 软件界面"}], ["meta", {"name": "twitter:title", "content": "go-music-dl 下载无损音乐并同步到 WebDAV"}], ["meta", {"name": "twitter:description", "content": "使用 go-music-dl 从网易云或 QQ 音乐搜索并下载无损音质歌曲，自动保存歌词与封面，并通过 WebDAV 协议将文件同步至云端存储，适合需要批量整理本地音乐库的用户。"}], ["meta", {"property": "og:description", "content": "使用 go-music-dl 从网易云或 QQ 音乐搜索并下载无损音质歌曲，自动保存歌词与封面，并通过 WebDAV 协议将文件同步至云端存储，适合需要批量整理本地音乐库的用户。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-27/go-music-dl-deba23c3d8dac004.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"go-music-dl 下载无损音乐并同步到 WebDAV\", \"description\": \"使用 go-music-dl 从网易云或 QQ 音乐搜索并下载无损音质歌曲，自动保存歌词与封面，并通过 WebDAV 协议将文件同步至云端存储，适合需要批量整理本地音乐库的用户。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/27/ai-go-music-dl/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/27/ai-go-music-dl/\", \"datePublished\": \"2026-12-27\", \"dateModified\": \"2026-12-27\", \"keywords\": [\"AI 应用\", \"开源软件\", \"go-music-dl\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-27/go-music-dl-deba23c3d8dac004.png"
oortImageHash: "deba23c3d8dac0043572212b695d59eaf6282cf54ee489c7f38e71ae8eb77e09"
---

想把手头网易云歌单里的无损歌曲存到 NAS 上，手动下载再上传太慢。go-music-dl 能直接搜索多平台资源，下载时自动处理歌词封面，还能在保存瞬间把文件推送到 WebDAV 服务器，省去了中间搬运步骤。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

相比浏览器插件只能单首下载且无法自动同步，go-music-dl 支持多源并发搜索，能一次性解析多个平台的无损资源。

它内置了 WebDAV 同步功能，下载完成即上传，避免了下载后还要手动拷贝到 NAS 的麻烦。不过，如果只需要偶尔听一首歌且不需要保存文件，网页版播放器更轻便。若对音质要求不高，普通下载工具也足够。go-music-dl 的优势在于批量处理时的自动化流程，特别是当需要同时保存音频、歌词和封面并同步到指定目录时，它的集成能力能显著减少重复操作。

## 2. 下载、安装和首次设置

[go-music-dl v1.1.13 下载与版本说明](https://github.com/guohuiyuan/go-music-dl/releases/tag/v1.1.13)

从 GitHub Releases 页面下载对应系统的安装包。

macOS 用户选择 DMG 文件，Linux 用户根据发行版选择 DEB 或 AppImage。双击 DMG 文件，将应用图标拖入应用程序文件夹。首次启动时，若系统提示安全警告，请右键点击应用选择打开，或在系统设置中允许运行。启动后，终端或日志窗口会打印一个 Web setup token，复制该 token 用于后续创建管理员账号。确保能访问 GitHub API 以验证安装包完整性，若下载失败可切换直连或镜像源。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/guohuiyuan/go-music-dl/tree/v1.1.13#readme) · [功能说明 322](https://github.com/guohuiyuan/go-music-dl/pull/322)

![go-music-dl 软件界面](/img/in-post/2026-12-27/go-music-dl-deba23c3d8dac004.png)

*图片来自 [go-music-dl v1.1.13 项目文档](https://github.com/guohuiyuan/go-music-dl/blob/v1.1.13/screenshots/web1.png)。*

1. 准备一段需要下载的歌曲名称，例如「周华健 真心英雄」，并确认你的 WebDAV 服务器地址、账号、密码及远端目录路径已准备好。

2. 打开 go-music-dl 应用，在搜索框输入「周华健 真心英雄」，软件会自动从网易云、QQ 音乐等默认来源并发搜索，最多等待 3 秒后展示已返回的结果。

3. 在搜索结果中找到目标歌曲，点击右侧的下载按钮。若需要无损音质，请确保在设置中已启用无损解析，软件会自动尝试获取最高可用音质。

4. 进入设置页面，找到 WebDAV 同步选项，填入服务器地址、账号、密码和远端目录，例如「/Music/Downloads」，保存设置。

5. 返回下载列表，观察任务状态。下载完成后，软件会自动将音频文件、同名 LRC 歌词和封面图片保存到本地，并立即通过 WebDAV 协议上传到指定远端目录。

6. 检查本地下载目录和 WebDAV 服务器上的文件。确认音频、歌词和封面均已存在，且文件名符合预期格式，如「周华健 - 真心英雄.flac」。

## 4. 怎么检查结果

在本地下载目录中，应能看到「周华健 - 真心英雄.flac」、「周华健 - 真心英雄.lrc」和「周华健 - 真心英雄.jpg」三个文件。

登录 WebDAV 服务器，检查远端目录中是否同步了这三个文件。若 WebDAV 同步失败，下载管理中的任务会显示「下载完成，有警告」，并展示具体错误原因，但本地文件仍可通过「打开文件目录」访问。注意，若多歌手连接符设置为「&」，文件名可能变为「周华健 & 成龙 - 真心英雄.flac」，需核对实际生成的文件名。

## 5. 遇到问题先查哪里

若 WebDAV 同步失败，检查设置中的地址、账号、密码和远端目录是否正确，可在设置页修改后重试。

若搜索结果中无无损音质，可能是来源平台未提供或 Cookie 过期，需在设置页更新对应平台的 Cookie。多源搜索最多等待 3 秒，若某平台响应慢，结果可能不全，可手动勾选特定来源并延长等待时间。若文件名不符合预期，可在「系统设置 → 下载与同步」中调整多歌手连接符，留空则保留来源原格式。

---

> **广告 · 自家服务**　不想在本地常驻模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
