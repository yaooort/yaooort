---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "tool:11397939"
oortCategory: "tool"
title: "用 GoAccess 分析 Nginx 日志，哪个接口访问最多，哪一页报了 503？"
subtitle: "用 8 条访问记录生成三份 HTML 报表，分开统计 GET 和 POST，合并分页参数，再从 5xx 请求里找出报错的页面。"
description: "用 8 条访问记录生成三份 HTML 报表，分开统计 GET 和 POST，合并分页参数，再从 5xx 请求里找出报错的页面。"
author: "Oort"
date: "2026-12-21"
slug: "rust-rust-lang-hashbrown"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["GoAccess", "Nginx", "日志分析", "开源工具"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/home-bg/5.jpg"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "用 GoAccess 分析 Nginx 日志，哪个接口访问最多，哪一页报了 503？"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary"}], ["meta", {"name": "twitter:title", "content": "用 GoAccess 分析 Nginx 日志，哪个接口访问最多，哪一页报了 503？"}], ["meta", {"name": "twitter:description", "content": "用 8 条访问记录生成三份 HTML 报表，分开统计 GET 和 POST，合并分页参数，再从 5xx 请求里找出报错的页面。"}], ["meta", {"property": "og:description", "content": "用 8 条访问记录生成三份 HTML 报表，分开统计 GET 和 POST，合并分页参数，再从 5xx 请求里找出报错的页面。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/home-bg/5.jpg\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"用 GoAccess 分析 Nginx 日志，哪个接口访问最多，哪一页报了 503？\", \"description\": \"用 8 条访问记录生成三份 HTML 报表，分开统计 GET 和 POST，合并分页参数，再从 5xx 请求里找出报错的页面。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/\", \"datePublished\": \"2026-12-21\", \"dateModified\": \"2026-12-21\", \"keywords\": [\"GoAccess\", \"Nginx\", \"日志分析\", \"开源工具\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
---

同一份 Nginx 日志，第一次看，访问最多的是 `/tags`，换了个参数再看，排第一的变成了 `/posts`。到底哪个页面访问量大？

<!-- more -->

原因是文章列表有分页。打开第一页、第二页，日志里就多了两个地址。如果想看哪个接口最忙，这几条记录得合起来算。要是想查哪一页报错，参数又得留着。

用 [GoAccess](https://github.com/allinurl/goaccess) 可以直接把现有的访问日志做成网页报表。手头有一份 `access.log` 就能查，不用给网站加统计代码，也不用把日志上传给别人。

## 1. 安装 GoAccess

**macOS**

```bash
brew install goaccess
```

**Ubuntu 或 Debian**

```bash
sudo apt update
sudo apt install goaccess
```

## 2. 把访问日志做成网页报表

我准备了 [8 条模拟访问记录](https://github.com/yaooort/yaooort/blob/main/.github/drafts/examples/goaccess.log)，先拿这份文件试一下。找个空目录，下载后直接生成报表。

```bash
curl -fL https://raw.githubusercontent.com/yaooort/yaooort/main/.github/drafts/examples/goaccess.log -o demo-access.log
goaccess demo-access.log --log-format=COMBINED --http-method=yes -o full.html
```

用浏览器打开当前目录下的 `full.html`，找到 **Requested URLs**，看 **Hits** 这一列。这里要看请求次数，同一个人连续刷新两次，也会算两次。

| 请求方法 | 地址 | 请求次数 |
| --- | --- | ---: |
| GET | /tags | 3 |
| GET | /posts?page=1 | 2 |
| GET | /posts?page=2 | 1 |
| POST | /posts | 1 |
| GET | /posts | 1 |

第一眼看，标签页有 3 次，文章列表首页只有 2 次。再往下看，列表第二页还有 1 次，没带页码的地址也有 1 次。

## 3. 合并分页参数，看哪个接口访问最多

还是这份日志，加上 `-q`，结果另存为 `summary.html`。两个文件都留着，方便来回对照。

```bash
goaccess demo-access.log --log-format=COMBINED --http-method=yes -q -o summary.html
```

| 请求方法 | 地址 | 请求次数 |
| --- | --- | ---: |
| GET | /posts | 4 |
| GET | /tags | 3 |
| POST | /posts | 1 |

这里有两个参数容易漏掉。

- `-q` 忽略问号后面的内容。文章列表的 3 个地址合并后，访问次数就是 2 + 1 + 1 = 4。
- `--http-method=yes` 把请求方法也算进去。读取列表的 GET 和提交文章的 POST 各占一行，避免把发文章也算成看列表。

如果网站的地址是 `/article?id=42`，想看哪篇文章最受欢迎，就要保留 `id`。反过来，像 `/article/42` 和 `/article/43` 这种写法，编号在路径里，加了 `-q` 也会分开统计。

## 4. 单独查一下报错的页面

前两份报表里，**Valid Requests** 都是 8，**Failed Requests** 都是 0。这里的 0 表示日志都能解析。打开 **HTTP Status Codes**，还能看到 1 次 500 和 1 次 503。

哪一页出了问题？先把状态码为 5xx 的记录筛出来，这次保留分页参数。

```bash
grep -E '" 5[0-9]{2} ' demo-access.log | goaccess - --log-format=COMBINED --http-method=yes -o errors.html
```

打开 `errors.html`，请求列表里只剩下 `GET /posts?page=2` 和 `GET /tags`，各 1 次。想知道哪个地址对应 503，直接查原始记录。

```bash
grep '" 503 ' demo-access.log
```

```text
192.0.2.3 - - [21/Dec/2026:08:00:03 +0800] "GET /posts?page=2 HTTP/1.1" 503 120 "-" "Demo"
```

这下就能拿着时间和第二页的地址去查应用日志了。如果只看合并后的报表，最多知道文章列表出过错，具体哪一页就看不出来了。

换成自己的日志时，先确认 Nginx 用的是 [COMBINED 格式](https://goaccess.io/man)。如果改过日志字段，先对一下解析成功的条数。报表里会有访问 IP 和请求参数，自己在本地打开就好。

---

> **广告 · 自家服务**　想给自己的工具接入大模型，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
