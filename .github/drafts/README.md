# Oort 每日 AI 和 Rust

[运行历史、采集摘要和草稿下载](https://github.com/yaooort/yaooort/actions/workflows/draft-week.yml)

2026-12-20 的预览没有发布。从北京时间 2026-12-21 起，计划每天 08:17 采集，一篇 AI、一篇 Rust。12:17 和 18:17 再检查，已有两篇就退出。调度可能延迟。保留原工作流文件名用于查找之前的草稿记录，七天自动停用已取消。

## 如何预览和暂停

- 在主分支点 **Run workflow** 只生成草稿和构建预览，手动重跑也不能发布。勾选 `check_only` 只采集、试跑，跳过写稿和构建。当日两篇已入库时不会再生成。
- [仓库变量](https://github.com/yaooort/yaooort/settings/variables/actions) `OORT_PUBLISH` 设成 `off` 可以暂停发布，继续采集和写稿。删除该变量恢复定时发布。要同时停止采集，可在 Actions 中停用本工作流。无需修改博客主题。
- 运行摘要列出数据源、返回记录数及错误。`oort-drafts-*` 里有 Markdown、当次 `sources.json` 和滚动 `index.json`，保留 30 天。仓库为公开仓库，具备读取权限的登录用户也能下载。草稿没有进入网站。
- 仅采集步骤有只读 GitHub 令牌。模型步骤只接收 [Actions Secret](https://github.com/yaooort/yaooort/settings/secrets/actions) `OPENAI_API_KEY` 和变量 `OPENAI_BASE_URL`、`OPENAI_MODEL`。使用 HTTPS OpenAI 兼容的 `/chat/completions` 接口。模型失败可重试一次。不要在变量或提交里写密钥。

## 来源与选题

| 用途 | 每次采集的范围 |
| --- | --- |
| AI 选题 | Hugging Face 热门、Qwen、GGUF 榜单和下载量，Hacker News、NVIDIA Developer Forums、V2EX、Linux.do、Reddit 的 LocalLLaMA、LocalLLM 和 StrixHalo，另读 llama.cpp 更新。Reddit 或 Linux.do 访问受限时尝试 HN 近 30 天指向原站的链接。 |
| 跑分 | Local AI Registry 用于筛选平台覆盖面。LocalMaxxing 按平台抓公开运行记录。AMD-Pro-Bench、GPUwerk 查模型索引和相关测试链接。只将带完整输入、输出、上下文和来源的匹配记录写进表格。 |
| 国内价格 | 目前跟踪 RTX 5090 32GB 单卡、DGX Spark、极摩客 EVO-X2 395 和 Mac Studio M5 Ultra。京东、淘宝公开商品页优先，无法读取时取中关村在线的在售电商栏、虎窝淘的淘宝在售价。什么值得买的讨论仅作热度信号。无有效标价就剔除该配置。采集日不代表商家更新日，标价不等于结算价格，不推算优惠。 |
| AI 工具与模型部署 | 对比资料不足时，从 Ollama、vLLM、SGLang、Transformers 等项目的 GitHub 正式版查最近三周内的更新，核对已合并 PR 的说明。也可从 Hugging Face 核对 GGUF 的上游模型、提交、分片数和字节数，附下载与校验示例。 |
| Rust | GitHub Trending Rust、仓库搜索、昨日和上周 Star 快照、crates.io 下载榜及新包、Lobsters 和 This Week in Rust。按可运行性、增量、提及和下载量筛选。不把累计下载或星标当成当日新增。 |

同一张硬件表要求模型 ID、量化和引擎一致，batch 为 1，排除异构多卡、开启推测解码及输入输出不完整的记录。优先匹配负载。发布时保留构建版本、权重来源、时间、后端与不同负载的限制，不能据此断言硬件性能倍数。第三方跑分由原作者提交。`market.py` 和 `qwen4.py` 仅保留早期稿件的回归样本，不参加每日选题。

Rust 在 GitHub 托管的 `ubuntu-24.04-arm` 运行器上使用 Debian 容器。命令行示例在 `experiment.py`，库示例在 `rustlib.py`。命令行工具从 Debian 安装。库从 Debian 安装源包后核对仓库与版本，用固定示例或 docs.rs 中符合限制的函数名生成测试，离线编译。不给运行容器网络、密钥、仓库写入或宿主机挂载权限。容器演示限制 2 核。只有实际退出成功且输出符合条件的候选才会写稿，不运行 README、评论或模型返回的任意命令。文章区分容器实际环境和读者本地复现方式。

## 去重和上线

采集读取已发布的 `oortTopic`、旧文和前八天的索引。硬件与 GGUF 按模型去重，工具更新按项目和版本，Rust 按 GitHub 仓库 ID。手动预览与正式采集相互独立，定时任务会重新核对当天数据。当天已发布时不再提交，遇到半套文章则停止并提示检查。

两篇都先存为 `draft: true`。单独的构建副本移除审阅标记和重复的一级标题，校验真实页面的规范 URL、描述、Open Graph、Twitter Card、BlogPosting、RSS、站点地图和唯一的 DemuxHUB 广告。只给新生成的文章插入明示广告，链接带 `rel="sponsored nofollow noopener"`。模型失败的基础稿或证据不完整的文章留在制品中，发布任务不会部分写入。

只有定时任务首次执行、日期正确、两篇通过构建且未关闭发布时，独立作业才获得 `contents: write`。只新增两个 `blog/posts/YYYY-MM-DD-*.md` 并生成 `blog/.vuepress/public/sitemap.xml`，一次快进推送至 main。现有 Vercel Git 集成负责部署，随后轮询两篇文章、RSS 和站点地图。若推送成功但线上检查超时，先核查 Vercel 状态和对应提交，补跑不会覆盖已有文件。

本地验证用 `python3 -B -m unittest discover -s .github/drafts` 和 `actionlint .github/workflows/draft-week.yml`。
