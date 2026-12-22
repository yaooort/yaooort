---
layout: "Post"
headerImage: "/img/home-bg/7.jpeg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "ai:app-1497050842"
oortCategory: "ai"
title: "用 Freefall 在网页搜索框里自动填入指定文字"
subtitle: "Freefall 是能用打字指令操作电脑的桌面助手。这篇笔记拿它在一个有两个输入框的网页上找到正确的搜索框并填入「周末露营清单」，通过指认位置、预演再执行三步确保没有填错地方。"
description: "Freefall 是能用打字指令操作电脑的桌面助手。这篇笔记拿它在一个有两个输入框的网页上找到正确的搜索框并填入「周末露营清单」，通过指认位置、预演再执行三步确保没有填错地方。"
author: "Oort"
date: "2026-12-22"
slug: "ai-freefall"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "Freefall", "桌面控制"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/22/ai-freefall/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-22/freefall-7af6b8ca5f893e92.png"}], ["meta", {"property": "og:image:alt", "content": "Freefall 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "用 Freefall 在网页搜索框里自动填入指定文字"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/22/ai-freefall/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-22/freefall-7af6b8ca5f893e92.png"}], ["meta", {"name": "twitter:image:alt", "content": "Freefall 软件界面"}], ["meta", {"name": "twitter:title", "content": "用 Freefall 在网页搜索框里自动填入指定文字"}], ["meta", {"name": "twitter:description", "content": "Freefall 是能用打字指令操作电脑的桌面助手。这篇笔记拿它在一个有两个输入框的网页上找到正确的搜索框并填入「周末露营清单」，通过指认位置、预演再执行三步确保没有填错地方。"}], ["meta", {"property": "og:description", "content": "Freefall 是能用打字指令操作电脑的桌面助手。这篇笔记拿它在一个有两个输入框的网页上找到正确的搜索框并填入「周末露营清单」，通过指认位置、预演再执行三步确保没有填错地方。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-22/freefall-7af6b8ca5f893e92.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"用 Freefall 在网页搜索框里自动填入指定文字\", \"description\": \"Freefall 是能用打字指令操作电脑的桌面助手。这篇笔记拿它在一个有两个输入框的网页上找到正确的搜索框并填入「周末露营清单」，通过指认位置、预演再执行三步确保没有填错地方。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/22/ai-freefall/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/22/ai-freefall/\", \"datePublished\": \"2026-12-22\", \"dateModified\": \"2026-12-22\", \"keywords\": [\"AI 应用\", \"开源软件\", \"Freefall\", \"桌面控制\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-22/freefall-7af6b8ca5f893e92.png"
oortImageHash: "7af6b8ca5f893e92d44f2325813fa39b6b72204961410749fe5d846cfa02bb89"
---

Freefall 是能用打字指令操作电脑的桌面助手。这次要办的事是在一个顶部有搜索框、底部有订阅邮箱的网页上，把「周末露营清单」填进正确的输入框并停下不提交。两个框挨着，容易搞混位置。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

对照阅读 · [Mac 自带的语音控制](https://support.apple.com/zh-cn/guide/mac-help/mh40719/27/mac/27)

Mac 自带的语音控制可以说出名称或显示编号来点按指定项目，找到输入框后同样能听写和编辑文字。

两者的区别只在于找到输入框的方式不同：语音控制靠你说出名称或编号来定位，Freefall 则根据屏幕内容判断位置，并且在执行前可以分步确认。当页面输入框多、名称相近时，语音控制需要先分辨编号。Freefall 会先指认位置让你过目再操作。如果输入框位置明确、名称好记，语音控制的步骤更直接。如果想先看清操作计划再决定是否执行，Freefall 的分步确认方式更合适。

## 2. 下载、安装和首次设置

[Freefall v0.3.0 下载与版本说明](https://github.com/walidboulanouar/freefall/releases/tag/v0.3.0)

Freefall 提供 Linux AppImage、macOS DMG 和 Windows MSI 三种安装包。

Mac 版要求苹果芯片且系统版本在 macOS 14 及以上，Windows 和 Linux 为预览版。Mac 上打开 DMG 后将应用拖入应用程序文件夹即可完成安装。该版本未签名，首次打开时系统会弹出安全警告，确认来源可靠后再继续操作。安装完成后从菜单栏启动 Freefall，首次使用可以选择 See it work first 观看一段固定滚动演示——这只是演示画面，不会实际点击或输入。之后按引导接入一个支持看图的模型才能正式操作。打开 Settings 进入 Privacy，按需开启 Private mode 限制哪些应用的内容会发送给云端模型，检查浏览器在允许范围内后再回到目标网页。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/walidboulanouar/freefall/tree/v0.3.0#readme)

| 手动选择的模式 | 发指令后看哪里 |
| --- | --- |
| Guide | 看它标出的是搜索框还是旁边的按钮。这里只指位置。 |
| Dry-run | 核对准备做的动作。预演完，搜索框里应该还是空的。 |
| Background | 重新发指令，检查实际填入的字。动鼠标不会让它停下，要在一秒内连按两次 Esc。 |

![Freefall 软件界面](/img/in-post/2026-12-22/freefall-7af6b8ca5f893e92.png)

*图片来自 [Freefall v0.3.0 项目文档](https://github.com/walidboulanouar/freefall/blob/v0.3.0/assets/freefall-app-onboarding-light.png)。*

1. 找一个不用登录的网页，最好有两个输入框，比如页面顶部的搜索框和底部的订阅框。把两个框都清空。等会儿除了看字有没有填对，还得看它填到了哪里。

2. 从菜单栏打开 Freefall。第一次用可以先点 See it work first 看一下滚动演示。这个演示是固定的，放完以后还得按引导接好支持看图的模型。别拿演示画面判断自己这台电脑能不能用。

3. 用云端模型时，屏幕内容可能发给模型。先关掉有个人信息的窗口，打开 Settings → Privacy，按需用 Private mode 限制共享范围。检查浏览器还在允许的范围内，再回到刚才的网页。

4. 先手动选 Guide，在菜单栏输入「帮我指出页面顶部的搜索框」。看它标的是搜索框还是订阅邮箱。如果指错了，先把网页滚回顶部，让搜索框露出来再试，不要急着让它填字。

5. 切换到 Dry-run，输入「在页面顶部的搜索框里填入周末露营清单，填完停下，不要提交」。先看它打算操作哪个输入框。预演结束时框里仍然是空的，这一步只看操作计划。

6. 确认位置对了，切到 Background，重新发送上面那句指令。它在应用里操作时，你的鼠标指针可以留在原地。想中途停下，在一秒内连按两次 Esc。最后回到网页，把搜索框和订阅框一起检查一遍。

## 4. 怎么检查结果

核对时分两步看。

第一步用 Guide 模式输入「帮我指出页面顶部的搜索框」，正确结果是指针标到顶部搜索框。如果网页没有滚回顶部让搜索框露出来，它可能错标到底部的订阅邮箱。第二步切到 Background 模式重新发送填入指令后，回到网页同时检查搜索框和订阅框：正确结果是搜索框内出现「周末露营清单」而订阅邮箱仍然为空。如果两个框里都出现了文字，说明位置判断出了偏差。

## 5. 遇到问题先查哪里

第一个容易选错的地方是搜索框位置：症状是指针标到了订阅邮箱而不是顶部搜索框，原因是页面没有滚回顶部、搜索框不在视野内。

先把网页滚回顶部让搜索框完全露出来，再用 Guide 重新指认。第二个是共享范围：症状是指令操作了预期之外的应用窗口，检查入口在 Settings 的 Privacy，开启 Private mode 后把不在范围内的窗口关掉，确认浏览器仍在允许列表中再回到网页操作。

---

> **广告 · 自家服务**　不想在本地常驻模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
