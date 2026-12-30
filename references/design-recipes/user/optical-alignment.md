---
name: "视觉对齐四步法"
slug: "optical-alignment"
kind: hybrid
source: "https://www.douyin.com/video/7695384311901506854"
source_type: video
transferability: web-native
related_sources:
  - "https://v.douyin.com/E_xlZeXIzk8/"
author: cuddles
created: 2026-12-30
tags: ["视觉对齐", "光学校正", "布局", "细节"]
when_to_use: "页面元素看着总差点意思、需要统一对齐线与图标光学校正时"
summary: "视觉对齐四步：元素先靠到同几条线（左右等宽、居中、同列左对齐），再按人眼视觉重心微调（播放三角右移、星/下载上提 1–3px），最后推广到按钮/卡片/整页"
template: "optical-alignment.html"
---

# 配方 · 视觉对齐四步法

## 0. 一句话

页面看着差点意思，多半不是配色或字体——先把元素靠到同几条线（左右留一样宽、该居中的居中、一列文字左对齐），再按人眼观感微调图标的重心（播放三角往右、星和下载往上）。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 先统一边距：左右严格等宽 | 内容区一个 `max-width` + 左右同值 `padding`（如 24px）；卡片、列表、标题共用一条 `--pad-x` | 人眼对「不对称」极其敏感；不等宽看起来像排版事故 | `--pad-x:24px`；所有层用同一个变量 |
| 2 | 该居中的就居中：每屏只有一个中轴 | 封面图、歌单名、播放/随机按钮居中；标题行与容器同一中轴 | 中轴是页面的「重心」，多一条中轴会让焦点散掉 | 居中块 `margin-inline:auto; text-align:center` |
| 3 | 同一列文字左对齐：一列歌名站成一条线 | 列表项标题用同一左边界（icon 右缘 + 8px gap），不要每项自己缩进 | 一列左对齐的列表形成纵向视觉线，扫读效率高 | `.list-item{display:grid;grid-template-columns:32px 1fr;gap:8px}` |
| 4 | 对齐后做「光学校正」，只调视觉重心不对称的图标 | 播放三角（左胖右尖）居中后看起来偏左 → 右移 1–3px；星星、下载（下重上轻）→ 上提 1–3px | 几何居中 ≠ 视觉居中；三角形左下重心会被看成整体偏左 | `.icon-play{transform:translateX(var(--opt-nudge-x))}`；`--opt-nudge-x:2px` |
| 5 | 光学校正不要滥用 | 方形/圆形对称图标（齿轮、关闭 ✕）不偏移；只调重心明显偏一侧的形状 | 无差别偏移会引入新的不对齐 | 只给三角、星、下载这类 icon 加 `.icon-optical` |
| 6 | 用辅助线自查（开发时） | 演示版在容器上加红色虚线：左右边距线、中轴、列表左对齐线、图标重心框 | 「看不见对齐线」是页面看着别扭的根因；画出来立刻定位问题 | 开发时 `outline:1px dashed var(--guards)`，交付前移除 |
| 7 | 校正范围逐级放大：图标 → 按钮 → 卡片 → 整页 | 先修图标（1–3px），再修按钮内「图标+文字」的垂直居中，再修卡片，最后整页级对齐 | 小尺度错位累积成「差一口气」的整体观感 | 四步走：icons → buttons → cards → page |
| 8 | 垂直节奏用 4/8px 基线 | 行高、间距、圆角都取 4 或 8 的倍数（8/12/16/24/32） | 间距也是没对齐的一部分 | `--space-1:4px; --space-2:8px; --space-3:12px; --space-4:16px; --space-6:24px` |

## 2. Design tokens

```css
:root{
  --bg:#E7E7E7;            /* 实测背景（占 51%） */
  --surface:#FCFCFC;       /* 实测卡片面 */
  --ink:#1C1A1A;
  --ink-2:#9D9393;         /* 实测次级灰 */
  --guard:#E5484D;         /* 辅助线红 */
  --accent:#1D4ED8;        /* 视频中「视觉对齐」章节蓝 */
  --content-w:min(680px,92vw);
  --pad-x:24px;
  --radius:16px;
  --opt-nudge-x:2px;       /* ⚠️ 推断：播放三角右移量（画面观感，非实测像素） */
  --opt-nudge-y:-2px;      /* ⚠️ 推断：星/下载上提量 */
  --dur-guide:200ms;
  --ease-out:cubic-bezier(.25,.46,.45,.94);
}
```

**字阶**：列表标题 16px / 次级 12–13px；封面区标题 24–28px；辅助线演示标签 12px。数值来自视频画面比例估算（✅ 画面量测），不是 CSS 原值。
**背景降级**：纯色浅灰 `#E7E7E7` 底 + `#FCFCFC` 卡片，无图无渐变，直接 CSS 实现。

## 3. 版式骨架

```
歌单页（视频演示用）：
  ├ 顶栏：返回 / 标题 / 更多（同一水平线居中）
  ├ 封面卡：居中（宽 min(320px, 80vw)，圆角 16px）
  ├ 标题行：居中（歌单名 + 一行 meta）
  ├ 操作行：两个并列按钮（播放 / 随机，等宽、居中对齐）
  └ 歌曲列表：每行 [序号/封面 32px][歌名 + 歌手] 左对齐成一条线
辅助层（演示开关）：红色虚线：左右边距、中轴、列表左对齐线、图标重心框
```

## 4. 组件配方（motion 核心组件与状态类，7 个）

```css
/* 1. 页面与统一左边距 */
.page{max-width:var(--content-w);margin:0 auto;padding:24px var(--pad-x);
  background:var(--bg);color:var(--ink)}

/* 2. 居中块 */
.center{display:grid;justify-items:center;text-align:center;margin-inline:auto}

/* 3. 列表行（统一左对齐） */
.list-item{display:grid;grid-template-columns:32px 1fr;gap:8px;align-items:center;
  padding:10px 0;border-bottom:1px solid rgba(28,26,26,.08)}
.list-item .title{text-align:left;font-size:16px;line-height:1.35}

/* 4. 图标光学校正（只给重心不对称的） */
.icon-optical{will-change:transform}
.icon-play{transform:translateX(var(--opt-nudge-x))}   /* 三角右移 */
.icon-star,.icon-download{transform:translateY(var(--opt-nudge-y))} /* 上提 */

/* 5. 图标与文字垂直居中 */
.btn-icon{display:inline-flex;align-items:center;justify-content:center;gap:8px;
  min-height:44px;border-radius:999px}

/* 6. 对齐辅助线（演示层，交付前删除） */
.guides{position:absolute;inset:0;pointer-events:none;opacity:0;
  transition:opacity var(--dur-guide) var(--ease-out)}
.guides.on{opacity:1}
.guides i{position:absolute;border:1px dashed var(--guard)}

/* 7. reduced-motion */
@media (prefers-reduced-motion: reduce){
  .guides{transition:none !important}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 显示对齐辅助线 | `opacity:0→1` | 200ms | `power2.out` | ⚠️ 推断（演示开关是配套补全） |
| 图标光学校正 | 静态 `translateX/translateY`（1–3px） | 0 | — | ✅ 画面观察（口播演示的位移） |

- **触发源**：演示用开关按钮「显示对齐线」（教学辅助；真实页面不需要这层）。
- **主时间轴**：只有 200ms 的辅助线淡入；正式交付时整条演示层都不存在。
- **GSAP 翻译**：`gsap.to('.guides',{opacity:1,duration:.2,ease:'power2.out'})`。
- **Motion 翻译**：`animate('.guides',{opacity:[0,1]},{duration:200,ease:[0.25,0.46,0.45,0.94]})`（GSAP / Motion 二选一）。
- **hover / 反馈规则**：同交互基准 —— 按钮 `:active scale(.98)`、`:focus-visible` 2px 焦点环。
- **prefers-reduced-motion 降级**：辅助线直接显示/隐藏，不做淡入。

## 6. 文案节奏

- 教学标题：`视觉对齐` + 英文小字 `OPTICAL ALIGNMENT`，章节大字居中。
- 口播文案给一句可以复制给 AI 的提示词：「做一下视觉对齐：左右边距统一，该居中的居中，同一列文字左边对齐；图标按看起来的重心微调（播放三角往右挪一点，星星和下载往上提一点）」。
- 列表文字：歌名 1 行 ≤14 字，次级 1 行 ≤16 字，不换行。

## 7. 别抄的部分

- **原片 App 的封面图、歌单名「深夜循环」、字体与配色**：演示载体，全部可换；只借「对齐手法」。
- **不要把所有元素都居中**：原片是「封面/标题居中 + 列表左对齐」的混合，如果整页全居中，长列表会变成扫读灾难。
- **光学校正不是篡改网格**：偏移 1–3px 是微调，不要为了让图标「看起来居中」去动整体 grid。
- **辅助线不要带进生产**：dev overlay 只用于调试。

## 8. 适用 / 不适用

- **适用**：落地页/歌单页/设置页的排版收尾、设计评审前的自查、vibe coding 给 AI 的收尾 prompt、图标按钮的光学校正。
- **不适用**：数据表格/仪表盘（严格列对齐优先，光学校正次要）、需要像素级精确的印刷版面（用排版软件而非 CSS 微调）。

## 9. 给 AI 的提示词

> 给我的页面做一次「视觉对齐」：1) 左右边距统一（全页同一 `--pad-x`、内容区 `max-width` 居中）；2) 该居中的居中（封面/标题/主按钮同一中轴）；3) 同一列文字左对齐（列表项 grid 32px+1fr，标题 text-align:left）；4) 图标做光学校正：播放三角 translateX(2px)、星星和下载 translateY(-2px)，对称图标不动；5) 垂直间距用 4/8px 基线；6) 临时加红色虚线辅助层（左边距、中轴、列表左线、图标重心框）供我检查，交付前删掉。不要改任何文案与配色。

## 10. 模板

同目录 `optical-alignment.html`（零依赖单文件：歌单页示例 + 「显示对齐线」开关 + 图标光学校正标注）。
