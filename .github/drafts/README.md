# 七天中文草稿试运行

[运行记录和下载](https://github.com/yaooort/yaooort/actions/workflows/draft-week.yml)

本期仅生成草稿，不发布。2026 年 12 月 20 日手动首跑，21 至 26 日北京时间 08:17 定时运行。若某天错过调度，当天可以在主分支手动补跑。最后一天成功后停用本工作流，Python 和工作流还有日期限制。不会自动切换成正式发布。

## 配置模型

1. 打开 [Actions Variables](https://github.com/yaooort/yaooort/settings/variables/actions)，点击 **New repository variable**，分别创建 `OPENAI_BASE_URL` 和 `OPENAI_MODEL`。地址示例为 `https://api.example.com/v1`，模型名使用供应商的实际 ID。
2. 打开 [Actions Secrets](https://github.com/yaooort/yaooort/settings/secrets/actions)，点击 **New repository secret**，创建 `OPENAI_API_KEY`。只填写 Key 本身，不加 `Bearer`。不要将密钥放入 Variables、URL、代码、日志或文章。
3. 写稿步骤使用 HTTPS、Bearer 认证和兼容 `POST /v1/chat/completions` 的接口。可用带路径前缀的网关。接口未配置、超时、输出不合格时生成中文基础稿。摘要会标明原因，不输出接口响应。配置后当天手动重跑会沿用已选主题，将当天的基础稿升级为模型稿，同一提示词版本的模型稿会跳过。提升 `practical.REVISION` 后可重写当天的稿件，失败则保留之前的模型稿。每次最多两个生成请求。仅发送公开的候选资料。

## 实用笔记

提示词和经核对的首日资料在 [practical.py](practical.py)。按“问题、环境、操作、结果”写短段落，模型只负责文字。脚本插入价格、跑分表、安装命令及使用示例，不执行采集到的命令，也不上传旧博文。

- 硬件要求对应配置的带日期报价及两条以上单机单并发记录。后续按采集源标注美国首发价或历史报价，排除不同内存档的起步价。固定长度耗时只估算生成阶段。比较时核对模型、量化及上下文。
- Rust 优先选 README 中有匹配安装和使用命令的项目，也支持仓库给出的源码启动方式。跳过缺少示例的项目和远程安装脚本。首日用版本文档补齐桌面端与命令行的区别。示例仍需人工检查后再执行。

## 审阅和恢复

每次成功后，打开运行详情，在 **Summary** 或 **Artifacts** 下载 `oort-drafts-20261220-…`。最近一份包含此前的草稿和 `index.json`，保留 30 天。仓库公开，具有读取权限的已登录用户也能下载。不要在草稿中加入私人内容。试运行期间保留最近一份完整的制品，以便后续读取去重记录。

- Rust 从日榜和 API 采样，按新增 Star 和已积累的快照排序，使用仓库 ID 去重。首日没有快照时不推算增量。
- 硬件比较候选产品系列在 Hacker News 上近一周与前一周的独立讨论数，参考近 30 天样本。仅选有厂商来源、硬件与单机测试记录相符的配置。热度不代表销量，测量结果只适用于对应模型和环境。
- 每类每天最多一篇。没有可信新内容就留空。文件中的网址和 SEO 字段仅供审稿，未生成线上页面。人工审阅时复核用量、数字、许可证和来源，尤其检查模型稿中的判断。
- 采集使用只读令牌。写稿不接收 GitHub 令牌。最后一天仅停用任务的独立作业有 Actions 写权限，不检出代码。

本地测试使用 `python3 -B -m unittest discover -s .github/drafts`。仅依赖 Python 标准库。
