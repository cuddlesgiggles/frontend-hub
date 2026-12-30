---
name: "36 种微交互展示片结构"
slug: "micro-interaction-reel"
kind: motion
source: "https://www.douyin.com/video/7716149261281620709"
source_type: video
transferability: motion-reel-only
related_sources:
  - "https://v.douyin.com/X4lWlAK9wdo/"
author: cuddles
created: 2026-12-30
tags: ["动效库", "宣传片", "黑底", "微交互"]
when_to_use: "做动效库/组件集的展示页或宣传片式排版时"
summary: "4K 黑底单色宣传片结构：6 列卡片墙陈列 36 个微交互缩略卡，章节大字（形/贝/果/雨）分隔段，3D 轻倾卡片矩阵，结尾「瞬间」点题；只借构图、网格与节奏，不借 3D 运镜"
template: "micro-interaction-reel.html"
---

# 配方 · 36 种微交互展示片结构

## 0. 一句话

黑底单色产品片式陈列：把 36 个微交互做成 6 列卡片墙，中间用超大汉字章节字切段，卡片矩阵轻微 3D 倾斜，最后一句标语收尾——给动效库/组件集做的展示结构。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 黑底 + 单色，让每格动效自己发光 | 底 `#040404`（实测 50.5%）；表面 `#101010` / `#141414`；描边 `#1B1B1B`；文字白/灰 | 深黑底 + 单色把 36 个风格各异的动效压成一个统一展厅 | `--bg:#040404; --surface:#101010; --line:#1B1B1B` |
| 2 | 6 列卡片墙（36 格），一格一个微交互 | 卡片宽高比约 4:3，gap 10–12px；每格：缩略预览 + 2–4 字标签（按钮切换 / 指纹扫描 / 进度反馈 / 卡片交互） | 高密度网格 = 一眼看完一个「库」的体量，客户先建立「这库有货」的认知 | `.reel-grid{grid-template-columns:repeat(6,1fr);gap:10px}` |
| 3 | 用超大汉字做章节隔断（形 / 贝 / 果 / 雨） | 每个章节只放一个 240–320px 单字，居中；随后接该章节的卡片演示 | 超大单字是最便宜的品牌记忆点 + 天然章节点 | `.reel-title{font-size:clamp(120px,22vw,320px);line-height:.9}` |
| 4 | 3D 轻倾卡片矩阵（静态倾斜，不做运镜） | `perspective:1200px; transform:rotateX(8deg) rotateZ(-6deg)` 的卡片墙 | 倾斜让密集网格出现纵深，网页用 transform 一次性搞定，不需要摄像机动画 | `.reel-grid.is-tilt{transform:rotateX(8deg) rotateZ(-6deg);transform-origin:50% 50%}` |
| 5 | 入场用极短爆发 + 长余韵（expo.out） | 卡片逐个 `opacity 0→1` + `y:24px→0`，stagger 40ms，时长 360ms | 快启动慢收尾最像「镜头推近」的顺滑感，适合大量元素同时出场 | `--ease-enter:cubic-bezier(.16,1,.3,1); --dur-enter:360ms` |
| 6 | 节奏卡点：约 1.5–2s 一个镜头，网页里改成「滚动/点击触发」 | 视频是音画同步卡点；网页用 `IntersectionObserver` 进入视口再播入场，不做自动轮播 | 自动循环的动效会让页面变成动态广告，失去可读性 | 每个 section 进入视口时才播一次，不重播 |
| 7 | 文案极少、全字卡 | 每屏只有：标签（2–4 字）、章节单字、结尾标语；不要段段落落 | 宣传片的阅读时间 2 秒，字数越少越记得住 | 标题 ≤6 字；副文 ≤14 字 |
| 8 | 只借构图与节奏，不借「4K 渲染」 | 不在页面做体积光/粒子/景深后期 | 那是视频后期成本，网页复刻会卡死低端机 | 用 CSS 渐变 + box-shadow 代替光效，能省就省 |

## 2. Design tokens

```css
:root{
  --bg:#040404;             /* 实测：占 50.49% */
  --surface:#101010;        /* 实测 */
  --surface-2:#141414;      /* 实测 */
  --line:#1B1B1B;           /* 实测 */
  --ink:#F2F2F2;
  --ink-2:#8A8A8A;
  --ink-3:#4A4A4A;
  --radius:12px;
  --gap:10px;
  --cols:6;
  --dur-enter:360ms;
  --ease-enter:cubic-bezier(.16,1,.3,1);  /* expo.out */
  --persp:1200px;
  --tilt-x:8deg;
  --tilt-z:-6deg;
}
```

**字阶**：章节单字 `clamp(120px, 22vw, 320px)`；卡片标签 11–12px；结尾标语 48–72px + 副标 13px。按 4K 画面比例估算换算到 CSS（✅ 画面量测）。
**背景降级**：纯深色 `#040404` + `#101010` 卡片，无 WebGL 无噪点图；如需质感用 `background-image:radial-gradient(...)` 轻微暗角即可。

## 3. 版式骨架

```
封面：6 列 × 6 行卡片墙（36 格：缩略图 + 2–4 字标签）
  ↓
章节 1：超大单字「形」→ 卡片墙放大演示（按钮切换/指纹扫描/进度反馈）
  ↓
章节 2：超大单字「贝」→ 2–3 个 UI 演示卡
  ↓
章节 3：超大单字「果」→ 3D 轻倾卡片矩阵（等距）
  ↓
结尾：居中大字「瞬间。」+ 一行副标题（≤14 字）
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 展示容器 */
.reel{min-height:100vh;background:var(--bg);color:var(--ink);overflow:hidden;
  font-family:system-ui,"PingFang SC","Microsoft YaHei",sans-serif}

/* 2. 卡片墙 */
.reel-grid{display:grid;grid-template-columns:repeat(var(--cols),1fr);gap:var(--gap);
  padding:var(--gap)}
.reel-grid.is-tilt{transform:rotateX(var(--tilt-x)) rotateZ(var(--tilt-z));
  transform-origin:50% 50%;perspective:var(--persp)}

/* 3. 单格卡片 */
.reel-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);
  aspect-ratio:4/3;display:flex;flex-direction:column;justify-content:flex-end;padding:10px;
  overflow:hidden;opacity:0;transform:translateY(24px)}
.reel-card.is-in{opacity:1;transform:none;
  transition:opacity var(--dur-enter) var(--ease-enter),transform var(--dur-enter) var(--ease-enter)}

/* 4. 卡片内标签 */
.reel-card__label{font-size:11px;color:var(--ink-2);letter-spacing:.04em}

/* 5. 章节大字 */
.reel-title{font-size:clamp(120px,22vw,320px);font-weight:800;line-height:.9;
  text-align:center;letter-spacing:-.02em;margin:0}

/* 6. 结尾标语 */
.reel-end{display:grid;place-items:center;gap:12px;min-height:60vh;text-align:center}
.reel-end h2{font-size:clamp(48px,8vw,72px);margin:0}
.reel-end p{font-size:13px;color:var(--ink-2);margin:0}

@media (max-width:720px){ .reel-grid{grid-template-columns:repeat(3,1fr)} }
@media (prefers-reduced-motion: reduce){
  .reel-card{opacity:1 !important;transform:none !important;transition:none !important}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 卡片入场 | `opacity:0→1`、`translateY:24px→0`，stagger 40ms | 360ms | `expo.out` | ⚠️ 推断（宣传片靠剪辑，拟合 0 段，按观感补全） |
| 章节大字出现 | `scale(.96)→1` + `opacity` | 420ms | `expo.out` | ⚠️ 推断（配套补全） |
| 3D 倾斜 | 静态 transform（不播动画） | 0 | — | ✅ 画面观察（画面中是固定倾斜网格） |
| 循环小预览 | 单格内 CSS keyframes 循环（如按钮切换） | 1200–1600ms | `linear` / `ease-in-out` | ⚠️ 推断（每格动效不同，自定） |

- **触发源**：`IntersectionObserver` 进入视口触发一次（网页改写）；原片是剪辑切镜 + BGM 卡点（⚠️ 不照搬自动轮播）。
- **主时间轴**：入场 `360ms expo.out` + `40ms` stagger；其余循环都是卡片内部的小动画，不属于主时间轴。
- **GSAP 翻译**：`gsap.from('.reel-card',{y:24,opacity:0,stagger:.04,duration:.36,ease:'expo.out'})`。
- **Motion 翻译**：`{duration:.36,ease:[0.16,1,0.3,1]}`，stagger 用 `delay: i*0.04`（GSAP / Motion 二选一）。
- **hover / 反馈规则**：卡片 hover 可加 1px 描边变亮 `#2A2A2A`（150ms）——配套补全 ⚠️。
- **prefers-reduced-motion 降级**：卡片直接终态显示，关闭循环小动画。

## 6. 文案节奏

- 卡片标签 2–4 字（按钮切换 / 指纹扫描 / 进度反馈 / 卡片交互）。
- 章节单字 1 字，结尾标语 ≤6 字（原片「瞬间。」），副标 ≤14 字（原片「让每一个交互，都踩在节奏上」）。
- 风格：短、硬、句号收尾；不用「极致、颠覆、赋能」。

## 7. 别抄的部分

- **4K 60fps 3D 运镜 / 镜头光晕 / 粒子 / 景深**：视频后期成本，网页不实时复刻。
- **原片「瞬间」文案、歌词 BGM、作者水印**：文案与音乐是作者的，换成你自己的品牌词。
- **不要用自动播放的视频当网页背景**：首屏放 `<video>` 背景会拖慢 LCP，也违背 reduced-motion。
- **36 个全动起来**：网页里同时跑 36 个循环动画会让低端机掉帧，用 hover/进入视口才播。

## 8. 适用 / 不适用

- **适用**：动效库 / 组件库展示页、开源项目发布页、作品集封面、短视频/宣传片风格的 landing 章节。
- **不适用**：需要长篇可读内容的官网、表单/后台工具、SEO 内容页（文字太少，爬虫无内容）。

## 9. 给 AI 的提示词

> 照「36 微交互展示片」的结构做一个纯黑底单色展示页：`--bg:#040404`、卡片 `#101010`、描边 `#1B1B1B`、文字 `#F2F2F2/#8A8A8A`。6 列卡片墙（移动端 3 列），每格 4:3、带 2–4 字标签和一个小循环微交互预览；卡片进入视口时 `opacity 0→1, translateY 24px→0`，360ms `cubic-bezier(.16,1,.3,1)`，stagger 40ms。中间插一段超大单字章节标题（clamp(120px,22vw,320px)），可选给卡片墙加 `perspective:1200px; rotateX(8deg) rotateZ(-6deg)` 静态倾斜。不要做自动轮播、不要 3D 运镜/粒子/光晕；必须写 `prefers-reduced-motion` 直接显示终态。

## 10. 模板

同目录 `micro-interaction-reel.html`（零依赖单文件：6 列卡片墙 + 章节大字 + 静态倾斜 + 进入视口入场动效）。
