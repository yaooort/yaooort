---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "tool:app-1453006141"
oortCategory: "tool"
title: "MROffice 用 AI 编辑真实 Word Excel 和 PowerPoint 文件"
subtitle: "MROffice 是浏览器加桌面端的办公套件，直接编辑 Word、Excel、PowerPoint 和 PDF 文件，内置 AI 可以就地改段落、表格和公式。适合需要在本地完成文档排版、数据处理和演示制作，同时借助 AI 加速的办公场景。"
description: "MROffice 是浏览器加桌面端的办公套件，直接编辑 Word、Excel、PowerPoint 和 PDF 文件，内置 AI 可以就地改段落、表格和公式。适合需要在本地完成文档排版、数据处理和演示制作，同时借助 AI 加速的办公场景。"
author: "Oort"
date: "2026-12-24"
slug: "tool-mroffice"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["AI 应用", "开源软件", "MROffice", "文档处理"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/24/tool-mroffice/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/in-post/2026-12-24/mroffice-2912f010a2f76ec9.png"}], ["meta", {"property": "og:image:alt", "content": "MROffice 软件界面"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "MROffice 用 AI 编辑真实 Word Excel 和 PowerPoint 文件"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/24/tool-mroffice/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary_large_image"}], ["meta", {"name": "twitter:image", "content": "https://www.yaooort.com/img/in-post/2026-12-24/mroffice-2912f010a2f76ec9.png"}], ["meta", {"name": "twitter:image:alt", "content": "MROffice 软件界面"}], ["meta", {"name": "twitter:title", "content": "MROffice 用 AI 编辑真实 Word Excel 和 PowerPoint 文件"}], ["meta", {"name": "twitter:description", "content": "MROffice 是浏览器加桌面端的办公套件，直接编辑 Word、Excel、PowerPoint 和 PDF 文件，内置 AI 可以就地改段落、表格和公式。适合需要在本地完成文档排版、数据处理和演示制作，同时借助 AI 加速的办公场景。"}], ["meta", {"property": "og:description", "content": "MROffice 是浏览器加桌面端的办公套件，直接编辑 Word、Excel、PowerPoint 和 PDF 文件，内置 AI 可以就地改段落、表格和公式。适合需要在本地完成文档排版、数据处理和演示制作，同时借助 AI 加速的办公场景。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/in-post/2026-12-24/mroffice-2912f010a2f76ec9.png\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"MROffice 用 AI 编辑真实 Word Excel 和 PowerPoint 文件\", \"description\": \"MROffice 是浏览器加桌面端的办公套件，直接编辑 Word、Excel、PowerPoint 和 PDF 文件，内置 AI 可以就地改段落、表格和公式。适合需要在本地完成文档排版、数据处理和演示制作，同时借助 AI 加速的办公场景。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/24/tool-mroffice/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/24/tool-mroffice/\", \"datePublished\": \"2026-12-24\", \"dateModified\": \"2026-12-24\", \"keywords\": [\"AI 应用\", \"开源软件\", \"MROffice\", \"文档处理\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
oortScreenshot: "/img/in-post/2026-12-24/mroffice-2912f010a2f76ec9.png"
oortImageHash: "2912f010a2f76ec9ee7419e2151b015b1fe90fa0f42c0cd57a36e4a146620740"
---

手里的 Word 文档要改格式、Excel 表要加公式、PPT 要调排版，打开三个编辑器来回切换很费时间。MROffice 把这些编辑器装进一个应用，选中内容告诉 AI 怎么改，它直接在原文件里操作。下面用一份具体的周报任务走完全流程。

<!-- more -->

## 1. 跟平时用的工具比，省了哪一步

MROffice 把 Word、Excel、PowerPoint、PDF 编辑器和 AI 面板放在同一个界面里，用浏览器或桌面端打开。

常见做法是用 Microsoft Office 分别处理每个文件再手动核对，MROffice 的优势在于选中表格或段落后直接对 AI 说出意图，它在原位修改并支持撤销。如果习惯在 Office 里用宏和 VBA，MROffice 目前也提供公式引擎和自动化接口。两个工具都能处理 .docx、.xlsx、.pptx 文件，差别在于 AI 是否在编辑器内部就地工作。

## 2. 下载、安装和首次设置

[MROffice v0.1.13 下载与版本说明](https://github.com/XinaTian/MROffice/releases/tag/v0.1.13)

Windows 用户到官网下载 EXE 安装包，双击运行即可安装。

macOS 用户下载磁盘映像 DMG 文件，打开后把应用拖到 Applications 文件夹。Linux 用户可选 DEB 包或 AppImage 文件，根据发行版选择对应格式。首次启动时需要登录 MR Office 账号完成授权。桌面端免费使用，AI 功能附带每日额度，超出后可选付费方案。安装完成后打开应用能看到文档、表格和演示的编辑器入口，AI 面板显示在侧边。

## 3. 拿一份样例从头做一遍

[使用说明](https://github.com/XinaTian/MROffice/tree/v0.1.13#readme)

![MROffice 软件界面](/img/in-post/2026-12-24/mroffice-2912f010a2f76ec9.png)

*图片来自 [MROffice v0.1.13 项目文档](https://github.com/XinaTian/MROffice/blob/v0.1.13/docs/screenshots/docs.png)。*

1. 准备一份周报文件，里面包含三个段落和多行数据的表格。打开 MROffice 桌面端，登录后点击新建或导入已有 .docx 文件。导入后确认段落和表格内容完整显示，编辑器界面右侧出现 AI 面板入口。

2. 在文档中找到需要修改的段落，用鼠标选中整段文字或双击某句话。AI 面板识别到选区后会显示输入框，准备接收指令。如果没有看到 AI 入口，检查编辑器顶部工具栏中的 Copilot 按钮是否已启用。

3. 在 AI 输入框里写明要求，比如「把这段改成正式语气并控制在三句话以内」。AI 会预览修改后的内容，确认无误后点击接受。每次变更都可以撤销，不满意时可以重新描述让 AI 再试一次。

4. 切换到表格编辑器打开 .xlsx 文件，选中需要计算的数据列。告诉 AI「在这列旁边加一列用 SUM 求和」。公式引擎会实时在浏览器中计算结果，输入 =A1B1+10 这类公式时立即显示数值。

5. 用同一个 AI 面板对演示文稿下指令，比如「给第三张幻灯片加一个标题」。选中形状或图表后说出修改要求，AI 在原位调整并预览效果。每项操作完成后编辑器会显示变更状态，便于逐条确认。

6. 完成所有编辑后通过导出功能把文件保存为 .docx、.xlsx 或 .pptx 格式。也可以导出为 PDF、Markdown、HTML 或 CSV。导出后的文件可以直接用 Microsoft Office 打开，格式和公式保持不变。

## 4. 怎么检查结果

导出 .docx 文件后用其他阅读器打开，检查段落语气是否正式、表格公式是否正确计算。

如果原始选区包含合并单元格，AI 处理时可能需要逐块选中再给指令。导出为 PDF 时核对公式结果是否显示正确数值而非公式文本。

## 5. 遇到问题先查哪里

AI 预览修改后必须先确认再接受，直接关闭面板不会自动保存变更。

导出格式列表中 CSV 只适用于表格编辑器，选错文件类型会得到空结果或截断数据。遇到这两种情况可以回到编辑状态重新选择范围或切换导出目标格式再操作一次。

---

> **广告 · 自家服务**　想在自己的工具里使用大模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
