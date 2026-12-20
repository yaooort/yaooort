"""Requested day-one topic. Price listings and independent measurements, not a lab ranking."""

DAY = "2026-12-20"
MODEL = "Qwen4-35B-A3B"
TOPIC = "ai:qwen4-35b-a3b-rtx5090-gb10-m5ultra-395"
# Public observations, checked manually on DAY. The platforms did not expose checkout prices.
OFFER = "https://detail.zol.com.cn/mini-desktop_pc/"
ROWS = [
    # Device, price scope, CNY, listing, quantization, baseline tok/s, MTP depth, MTP tok/s, test
    (
        "RTX 5090 32GB",
        "淘宝飞之翔电脑店，多款单卡",
        54490,
        "https://tao.hooos.com/goods_JeW2nwKIRtqrWzJ8oNhXXMsvta-0Rakk7FBO4mqdppSv.html",
        "Q4_K_M",
        219,
        2,
        280,
        "https://www.reddit.com/r/LocalLLM/comments/1yo0uf0/basalt_vs_llamacpp_on_an_rtx_5090_qwen435ba3b/",
    ),
    (
        "DGX Spark",
        "天猫，GB10，128GB / 4TB",
        34999,
        OFFER + "index2146064.shtml",
        "Q4_K_M",
        54.6,
        3,
        64.4,
        "https://gpuwerk.com/blog/qwen4-35b-a3b-dgx-spark/",
    ),
    (
        "Mac Studio",
        "京东，M5 Ultra，80 核 GPU，96GB / 1TB",
        56749,
        OFFER + "index2176015.shtml",
        "UD-Q4_K_M",
        100,
        2,
        150,
        "https://libre-software.net/ai/qwen4-35b-a3b-mac-studio-m5-ultra/",
    ),
    (
        "Ryzen AI Max+ 395",
        "京东，极摩客 EVO-X2，128GB / 2TB",
        20999,
        OFFER + "index2126246.shtml",
        "UD-Q4_K_M",
        None,
        2,
        68.93,
        "https://www.localmaxxing.com/en/runs/cmxfr698b0003tb01kf8vz5gp",
    ),
]


def evidence(day):
    if day != DAY:
        raise ValueError("The manual price observations are dated")
    samples = []
    for label, config, price, url, quant, off, depth, on, test in ROWS:
        samples.append(
            {
                "device": label,
                "listing": config,
                "cny": price,
                "price_url": url,
                "model": MODEL,
                "quant": quant,
                "baseline": off,
                "depth": depth,
                "mtp": on,
                "test": test,
            }
        )
    return {
        "id": TOPIC,
        "name": MODEL + " RTX 5090 DGX Spark Mac Studio Ryzen AI Max+ 395",
        "checked": day,
        "model": MODEL,
        "observations": samples,
        "scope": "人工选题，电商公开标价，未核实结算价，独立来源，不同负载",
    }


def metadata(f):
    labels = [r["device"].removesuffix(" 32GB") for r in f["observations"]]
    devices = "、".join(labels[:-1]) + " 和 " + labels[-1]
    return (
        devices.replace("Ryzen AI Max+ 395", "395") + " 跑 " + f["model"] + " 有多快？",
        f"对照 {devices} 的国内标价和 {f['model']} 公开跑分，看看打开 MTP 后单人出字速度与多人总吞吐量的变化。",
    )


def sections(f):
    if f != evidence(f["checked"]):
        raise ValueError("Mismatched model, price snapshot or source")
    prices = [
        f"{DAY} 查到的淘宝、天猫和京东公开标价。淘宝记录来自虎窝淘，其余来自中关村在线的“在售电商”一栏。没进结算页，优惠和库存以下单时为准。",
        "",
        "| 硬件 | 具体配置和渠道 | 标价 |",
        "| --- | --- | --- |",
    ]
    speeds = [
        f"模型统一用 [{MODEL}](https://huggingface.co/Qwen/Qwen4-35B-A3B)，引擎都是 `llama.cpp`。只看单个请求开始出字后的速度，单位是 token/s。",
        "",
        "MTP 会提前猜后面几个 token，再由模型验证。表里把开关分开，最后一列按 512 ÷ 开启后的速度估算，不含加载模型和处理输入的时间。",
        "",
        "| 平台和原始记录 | 量化 | 关闭 MTP | 开启 MTP（深度） | 输出 512 个 token |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in f["observations"]:
        prices.append(f"| {r['device']} | [{r['listing']}]({r['price_url']}) | {r['cny']:,} 元 |")
        off = "未报告" if r["baseline"] is None else f"{r['baseline']:g}"
        speeds.append(
            f"| [{r['device']}]({r['test']}) | {r['quant']} | {off} | 约 {r['mtp']:g}（{r['depth']}） | {512 / r['mtp']:.2f} 秒 |"
        )
    card, spark, mac, amd = f["observations"]
    prices += [
        "",
        "5090 是桌面版单卡。比价页另列了 500 元券，能用的话是 53,990 元。跑分那台还装了 Ryzen 9 9950X3D 和 64GB DDR5。",
        "",
        f"按标价算，这张卡和 Mac Studio 整机只差 {mac['cny'] - card['cny']:,} 元。要从头攒一台机器，CPU、主板、内存、电源和散热都还没算。",
        "",
        "Mac 的比价页写着 30 核 CPU 配 80 核 GPU，跟[苹果规格表](https://www.apple.com.cn/mac-studio/specs/)对不上。跑分原机是 36 核 CPU、80 核 GPU、96GB 内存。这个报价只作预算参考，购买前要看清所选配置。",
    ]
    gap = abs(512 / amd["mtp"] - 512 / spark["mtp"])
    speeds += [
        "",
        "四份记录用的量化文件、程序版本和输入都不完全相同。5090 跑 Java 代码，Mac 取代码、表格和文章的平均值，Spark 用了 12 条混合提示词，395 跑的是代码题。395 的记录只给了[开启 MTP 的成绩](https://amd-pro-bench.com/models/qwen/qwen4-35b-a3b)，报价用的是同芯片、同内存容量的整机。",
        "",
        f"看 395 和 Spark 就知道为什么要翻原帖。按表里的速度算，输出 512 个 token 只差 {gap:.2f} 秒。两边连题目都不一样，我不会凭这半秒就判谁快。",
        "",
        "5090 那组跑的是同一道 Java 题。MTP 深度设为 2，约 72% 的草稿 token 被接受，速度约 280 token/s。调到 8，接受率掉到约 22%，速度也掉到约 165 token/s。原帖还把 KV 缓存从 F16 换成了 Q8_0，单独换缓存时测到约 216 token/s。",
        "",
        "同样调深度，Mac Studio 的表现又不同。用更新后的 MTP 权重和 `llama.cpp b13044`，深度 2、3、4 分别跑了 150、160、162 token/s。",
        "",
        "Spark 上一个人用，打开 MTP 从 54.6 提到 64.4。换成 16 个并发请求，[关闭时的总吞吐](https://gpuwerk.com/assets/benchmarks/gb10-2026-12-06/qwen4-lcpp-q4.txt)是 218.2，[开启后](https://gpuwerk.com/assets/benchmarks/gb10-2026-12-06/qwen4-lcpp-q4-mtp.txt)反而只有 199.4 token/s。",
    ]
    example = """想让几台机器跑同一套题，可以先关掉 MTP，统一用 [Unsloth 的 UD-Q4_K_M 两个分片](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-Q4_K_M)，合计约 35.2 GB。下到同一目录，指定第一个文件即可。

用支持 Qwen4 的同一版 [llama-bench](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md)，在模型目录执行。

```bash
llama-bench \\
  -m Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf \\
  -ngl 99 -fa on --lazy-mode on \\
  -p 512 -n 128 -r 5
```

`pp512` 是处理输入的速度，`tg128` 是生成速度。这里给的是统一复测的方法，上表来自各自的公开记录。"""
    return [
        ("先看买到的是什么", "\n".join(prices)),
        ("同一个 Qwen，开了 MTP 能快多少", "\n".join(speeds)),
        ("自己怎么跑一遍", example),
    ]
