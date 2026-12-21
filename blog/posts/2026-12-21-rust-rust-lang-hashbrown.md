---
layout: "Post"
headerImage: "/img/home-bg/5.jpg"
useHeaderImage: true
headerMask: "rgba(20, 29, 42, .55)"
draft: false
oortTopic: "rust:155119796"
oortCategory: "rust"
title: "Rust hashbrown · 用 HashMap 统计接口出现的次数"
subtitle: "用 HashMap 统计接口出现的次数。用 hashbrown 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。"
description: "用 HashMap 统计接口出现的次数。用 hashbrown 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。"
author: "Oort"
date: "2026-12-21"
slug: "rust-rust-lang-hashbrown"
permalinkPattern: "/post/:year/:month/:day/:slug/"
tags: ["Rust", "Cargo", "hashbrown"]
head: [["link", {"rel": "canonical", "href": "https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/"}], ["meta", {"property": "og:image", "content": "https://www.yaooort.com/img/home-bg/5.jpg"}], ["meta", {"property": "og:type", "content": "article"}], ["meta", {"property": "og:title", "content": "Rust hashbrown · 用 HashMap 统计接口出现的次数"}], ["meta", {"property": "og:url", "content": "https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/"}], ["meta", {"property": "og:locale", "content": "zh_CN"}], ["meta", {"name": "twitter:card", "content": "summary"}], ["meta", {"name": "twitter:title", "content": "Rust hashbrown · 用 HashMap 统计接口出现的次数"}], ["meta", {"name": "twitter:description", "content": "用 HashMap 统计接口出现的次数。用 hashbrown 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。"}], ["meta", {"property": "og:description", "content": "用 HashMap 统计接口出现的次数。用 hashbrown 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。"}], ["script", {"type": "application/ld+json"}, "{\"image\": \"https://www.yaooort.com/img/home-bg/5.jpg\", \"@context\": \"https://schema.org\", \"@type\": \"BlogPosting\", \"headline\": \"Rust hashbrown · 用 HashMap 统计接口出现的次数\", \"description\": \"用 HashMap 统计接口出现的次数。用 hashbrown 写个小程序，附 Cargo 依赖版本、完整代码和 Linux ARM64 下的运行输出。\", \"inLanguage\": \"zh-CN\", \"url\": \"https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/\", \"mainEntityOfPage\": \"https://www.yaooort.com/post/2026/12/21/rust-rust-lang-hashbrown/\", \"datePublished\": \"2026-12-21\", \"dateModified\": \"2026-12-21\", \"keywords\": [\"Rust\", \"Cargo\", \"hashbrown\"], \"author\": {\"@type\": \"Person\", \"name\": \"Oort\", \"url\": \"https://www.yaooort.com/\"}}"]]
---

日志里有三条请求，两条是同一个路径，怎么把每条路径的次数分别记下来？

<!-- more -->

## 1. 新建项目并固定版本

[GitHub Actions 运行记录](https://github.com/yaooort/yaooort/actions/runs/50702646333)。运行器是 4 核 Ubuntu 24.04 ARM64，示例在断网容器里运行，上限 2 核。

实跑用的是 Debian 13 的 [hashbrown 0.14.5](https://docs.rs/hashbrown/0.14.5/) 源包，编译器为 `rustc 1.85.1 (4eb161250 2025-03-15) (built from a source tarball)`。本地装好 Rust 和 Cargo 后，可以用 crates.io 的同版本复现，先拉取依赖。

```bash
cargo new --edition 2021 oort_demo
cd oort_demo
cargo add hashbrown@=0.14.5
cargo fetch
```

可以先把每条请求的路径取出来，读到一个就更新一次。这样只需要保存各条路径的计数。

## 2. 用 HashMap 统计接口出现的次数

把 `src/main.rs` 改成下面这样。

```rust
fn main() {
    let mut hits = hashbrown::HashMap::new();
    for path in ["/posts", "/tags", "/posts"] {
        let count = hits.entry(path).or_insert(0);
        println!("{}: {} -> {}", path, *count, *count + 1);
        *count += 1;
    }
    println!("/posts={} /tags={}", hits["/posts"], hits["/tags"]);
}
```

entry 找到对应的条目，or_insert(0) 只在路径首次出现时插入 0。拿到可变引用以后再加 1。

## 3. 断网运行和输出

```bash
cargo run --offline --quiet
```

```text
/posts: 0 -> 1
/tags: 0 -> 1
/posts: 1 -> 2
/posts=2 /tags=1
```

这次运行的退出码是 0。

第二次遇到 /posts 时，or_insert(0) 返回的是已有的计数。它不会把上一次的结果清零。

项目地址 [rust-lang/hashbrown](https://github.com/rust-lang/hashbrown)

---

> **广告 · 自家服务**　给脚本接大模型时，可以用我的 <a href="https://demuxhub.com/" rel="sponsored nofollow noopener" target="_blank">DemuxHUB 大模型 API 中转站</a>。支持 OpenAI 兼容接口。
