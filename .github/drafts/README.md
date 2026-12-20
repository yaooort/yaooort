# 七天中文草稿试运行

[运行记录和下载](https://github.com/yaooort/yaooort/actions/workflows/draft-week.yml)

本期仅生成草稿，不发布。2026 年 12 月 20 日手动首跑，21 至 26 日北京时间 08:17 定时运行。若某天错过调度，当天可以在主分支手动补跑。最后一天成功后停用本工作流，Python 和工作流还有日期限制。不会自动切换成正式发布。

## 配置模型

1. 打开 [Actions Variables](https://github.com/yaooort/yaooort/settings/variables/actions)，点击 **New repository variable**，分别创建 `OPENAI_BASE_URL` 和 `OPENAI_MODEL`。地址示例为 `https://api.example.com/v1`，模型名使用供应商的实际 ID。
2. 打开 [Actions Secrets](https://github.com/yaooort/yaooort/settings/secrets/actions)，点击 **New repository secret**，创建 `OPENAI_API_KEY`。只填写 Key 本身，不加 `Bearer`。不要将密钥放入 Variables、URL、代码、日志或文章。
3. 写稿步骤使用 HTTPS、Bearer 认证和兼容 `POST /v1/chat/completions` 的接口。可用带路径前缀的网关。接口未配置、超时、输出不合格时生成中文基础稿。摘要会标明原因，不输出接口响应。配置后当天手动重跑会沿用已选主题，将当天的基础稿升级为模型稿，同一提示词版本的模型稿会跳过。提升 `practical.REVISION` 后可重写当天的稿件，失败则保留之前的模型稿。每次最多两个生成请求。仅发送公开的候选资料。

## 首日硬件选题

12 月 20 日按指定的四个平台重做硬件稿。[qwen4.py](qwen4.py) 是人工查价与跑分来源记录，仅限当天使用。京东、淘宝、天猫的标价由中关村在线和虎窝淘转录，结算价未核实。四份 Qwen4 记录使用不同提示词、量化文件和 MTP 设置，分别列示。不能据此计算严格的跨机性能排名。重写时保留已生成的 Rust 稿。

## 实用笔记

[practical.py](practical.py) 给模型提供已核对的事实，按“问题、环境、操作、结果”写短段落。原始价格和跑分表、安装方法、示例命令和实际标准输出由代码插入。不会上传原有博文，也不执行 README 或模型提供的命令。

- [market.py](market.py) 中旧版苹果样本仅用于校验。国内在售全价按配置匹配，缺货、美元、首发价和低配起价不能用。后续先筛选带日期、在售标志和配置的国内零售记录，要求模型实例、量化、引擎版本、上下文、并发和输出长度一致。没有合适的组合时，只在苹果中国官网当日可发货的官方翻新机里做单独对比，注明芯片级参考成绩。不会将翻新价与全新机价格混用。
- 自动备选的 Mac 对比取 llama.cpp 社区 Llama 2 7B Q4_0 的 pp512 和 tg128。不同批次的第三方记录不能视为严格控制变量的实测。
- [experiment.py](experiment.py) 仅读取预先审核的项目和命令。准备官方 ARM64 包和模拟输入，在无网络、无密钥、只读根文件系统的容器内验证版本、退出码和输出。首日示例使用 Anarlog 的实际数据库结构，另附测试库。手动运行勾选 `check_only` 时只采集和试跑，不调用模型。

## 审阅和恢复

每次成功后，打开运行详情，在 **Summary** 或 **Artifacts** 下载 `oort-drafts-20261220-…`。最近一份包含此前的草稿和 `index.json`，保留 30 天。仓库公开，具有读取权限的已登录用户也能下载。不要在草稿中加入私人内容。试运行期间保留最近一份完整的制品，以便后续读取去重记录。

- Rust 从日榜和 API 采样，按新增 Star 和已积累的快照排序，使用仓库 ID 去重。首日没有快照时不推算增量。只在可实跑的项目里选择，缺少正增长时可以选择星标过万的项目，不称其为今日热门。
- 硬件比较候选产品系列在 Hacker News 上近一周与前一周的独立讨论数，参考近 30 天样本。仅选有厂商来源、硬件与单机测试记录相符的配置。热度不代表销量，测量结果只适用于对应模型和环境。
- 每类每天最多一篇。没有可信新内容就留空。文件中的网址和 SEO 字段仅供审稿，未生成线上页面。人工审阅时复核用量、数字、许可证和来源，尤其检查模型稿中的判断。
- 采集使用只读令牌。写稿不接收 GitHub 令牌。最后一天仅停用任务的独立作业有 Actions 写权限，不检出代码。

本地测试使用 `python3 -B -m unittest discover -s .github/drafts`。单元测试仅依赖 Python 标准库。实跑还需要 ARM64 GitHub Actions 和 Docker。
