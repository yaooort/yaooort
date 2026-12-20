# 博客美术资源

首页横幅使用内置 ImageGen 生成。原始构图按三种宽度输出为 WebP，分享卡片使用 1200 × 630 的 JPEG。对应文件为 `blog/.vuepress/public/img/oort/observatory-*.webp` 和 `blog/.vuepress/public/img/oort/share.jpg`。

## 横幅生成提示词

A finished original edge-to-edge cinematic panoramic illustration for the Oort personal technology blog, extremely wide landscape 3.5:1 banner composition, no typography. A serene vast deep indigo and mineral blue starry sky with an ethereal dusting of teal Milky Way nebula and a single thin diagonal white shooting star near the middle. On the RIGHT, a small, beautifully detailed, white astronomical observatory dome with its telescope slit open, warm amber glowing windows and a tiny amber-lit path, on a pine-covered dark mountain ridge overlooking a luminous glacial blue lake. Layered blue alpine silhouettes evaporate into cyan mist at the horizon with just a narrow band of soft peach alpenglow behind the dome. The brightest detail is on the right, the dome centered around x=76%, y=55%. Tiny atmospheric white stars throughout. LEFT 45 percent is quiet uninterrupted very dark navy sky shading into low shadowy hills, low contrast there for white text to be added later. All key imagery in the center horizontal 55 percent of the canvas height so that it can crop to a wide web banner. High-end illustrated travel poster meets painterly sci-fi landscape concept art, delicate fine textured brushwork and luminous highlights, cinematic sense of scale and depth, serene, intentional visual hierarchy. Full bleed rectangular artwork only. No words, no letters or numbers, no graphics or UI, no borders, no watermark, no people.

## 文章封面

封面在 `blog/.vuepress/public/img/covers/`。使用项目已有的 Oh, Vue Icons 中的 Simple Icons 图形和单独绘制的背景，宽高比为 8∶5。封面与文章的对应关系保存在各篇 Markdown 的 `headerImage` 中。发布文章时可直接放入新的 WebP 并更新相应字段，原始照片仍保留在原路径。

列表优先加载 `covers/thumb/` 里的 480 × 300 缩略图。新封面可以先只提供大图，构建时会检查同名缩略图是否存在。
