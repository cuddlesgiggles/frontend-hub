---
name: "计数步进器十式微动效"
slug: "counter-stepper-motions"
kind: motion
source: "https://www.douyin.com/video/7723596383105715519"
source_type: video
transferability: web-native
related_sources:
  - "https://v.douyin.com/DJPMKfyt59Q/"
author: cuddles
created: 2026-12-30
tags: ["计数器", "步进器", "数字动效", "微交互"]
when_to_use: "做数量加减、步进器、计数器控件时"
summary: "「− 数字 +」步进器的 10 种反馈变体：回弹滚字 / 液滴汇入 / 机械翻页 / 拉动加减 / 长按加速 / 侧边跷板 / 层叠计数 / 点阵跳字 / 伸缩胶囊 / 玻璃游标；数字变化用位移+遮罩，不用重排"
template: "counter-stepper-motions.html"
---

# 配方 · 计数步进器十式微动效

## 0. 一句话

「− 数字 +」步进器的十种反馈变体：数字用位移 + 遮罩翻页，不重排布局；主时间轴统一 180–260ms，十种方案只换数字变化的那一下。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 数字变化用位移 + 遮罩，不重排 | 数字放在固定宽高容器里，`overflow:hidden`；新旧数字上下各占一层 `translateY(±100%)` | 文字变化若重排会抖动；位移 + overflow 遮罩是最便宜的「滚轮」 | `.num{overflow:hidden;height:1em} .num span{display:block}` |
| 2 | 十种变体分类：滚动 / 落滴 / 翻页 / 拖动 / 长按 / 跷板 / 叠层 / 点阵 / 胶囊 / 游标 | 01 回弹滚字（上下滚轮+过冲）02 液滴汇入（小圆滴飞入）03 机械翻页 04 拉动加减（刻度尺拖拽）05 长按加速（环形进度）06 侧边跷板 07 层叠计数 08 点阵跳字 09 伸缩胶囊（宽度随数值）10 玻璃游标（圆点滑动） | 同功能十变体，让使用者挑一种风格；状态机一致，只有视觉层不同 | 底栏 −/+ 不变，只换中间数字容器样式 |
| 3 | 主时间轴 180–260ms，数字滚动 `power2.out` | 滚字 220ms `cubic-bezier(.25,.46,.45,.94)`；回弹（01/07）用 `cubic-bezier(.34,1.56,.64,1)` 过冲 6% | 拟合 M1–M6 为 133–267ms 的垂直位移，其中两段检测到过冲 | `--dur-num:220ms; --ease-num:cubic-bezier(.25,.46,.45,.94)` |
| 4 | 步进按钮是 44×44 圆形 + :active 缩放 | 按钮 44px 圆，按下 `scale(.92)` 90ms；长按（05）用 `setInterval` 100ms 加速 | 材质上「按下去有反馈」，跟手；触控目标够大 | `.step-btn{width:44px;height:44px;border-radius:50%}` |
| 5 | 朝向：只动数字与按钮，容器不动 | 整个步进器（− 数字 +）位置不变；只有数字内容与按钮反馈动 | 控件在页面里是稳定锚点，动太多会抢内容注意力 | 外层 `width` 固定；动态只有内部 |
| 6 | 单选一种变体，别十种全上 | 每个页面/产品只选 1 个主变体（其余作为备选），时长与缓动统一 | 十种若同时出现，每种 200ms 就是一场噪音 | 一个 `data-variant` 属性选一种 |
| 7 | reduced-motion：数字直接换，不做滚轮 | 关闭 translate/过冲，只留 150ms 透明度 | 滚动数字对前庭敏感用户不友好 | `@media (prefers-reduced-motion: reduce){ .num span{transition:none!important} }` |

## 2. Design tokens

```css
:root{
  --bg:#EEEEEE;             /* 实测背景 */
  --surface:#F6F6F8;        /* 实测卡片面 */
  --surface-2:#EBECF0;      /* 实测次面 */
  --ink:#3B384B;            /* 实测深字色 */
  --ink-2:#848385;          /* 实测次字 */
  --accent:#3B82F6;         /* 占位主色，可换 */
  --danger:#E5484D;
  --radius-pill:999px;
  --btn:44px;
  --dur-num:220ms;
  --ease-num:cubic-bezier(.25,.46,.45,.94);     /* power2.out */
  --ease-spring:cubic-bezier(.34,1.56,.64,1);   /* 轻过冲 */
  --dur-press:90ms;
}
```

**字阶**：主数字 28–36px 等宽数字（`font-variant-numeric: tabular-nums`）；按钮符号 20px；底部标注 12px。
**背景降级**：浅灰纯底 `#EEEEEE`，无纹理；深色变体（03/10）用 `#1B1B1F` 底 + `#FFFFFF` 数字即可。

## 3. 版式骨架

```
单屏演示（居中）：
  ┌──────────────────────────────┐
  │  (−)      数字       (+)     │   ← 一个步进器，水平居中
  └──────────────────────────────┘
  底部：编号 + 方案名（01 回弹滚字）
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 步进器容器 */
.stepper{display:flex;align-items:center;gap:14px;padding:10px 14px;
  background:var(--surface);border-radius:var(--radius-pill);
  box-shadow:0 6px 20px rgba(59,56,75,.10)}

/* 2. 加减按钮（44px 圆） */
.step-btn{width:var(--btn);height:var(--btn);border-radius:50%;border:0;cursor:pointer;
  background:var(--surface-2);color:var(--ink);font-size:20px;
  display:grid;place-items:center;transition:transform var(--dur-press) ease}
.step-btn:active{transform:scale(.92)}

/* 3. 数字窗口（滚字遮罩） */
.num{position:relative;width:3ch;height:1.15em;overflow:hidden;text-align:center;
  font:700 32px/1.15 ui-monospace,SFMono-Regular,Consolas,monospace;
  font-variant-numeric:tabular-nums;color:var(--ink)}
.num .digit{display:block;height:1.15em;transition:transform var(--dur-num) var(--ease-num)}
.num.roll .digit{transform:translateY(-1.15em)}

/* 4. 伸缩胶囊变体（09：宽度随位数） */
.stepper.pill .num{width:calc(var(--digits,1) * 1ch + .6em);
  transition:width var(--dur-num) var(--ease-num)}

/* 5. 圆点游标变体（10） */
.cursor-dot{width:10px;height:10px;border-radius:50%;background:var(--accent);
  transform:translateX(calc(var(--idx,0) * var(--step-x)));transition:transform var(--dur-num) var(--ease-num)}

/* 6. reduced-motion */
@media (prefers-reduced-motion: reduce){
  .num .digit,.step-btn,.cursor-dot{transition:none !important}
  .step-btn:active{transform:none}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 点击 + / − | 数字滚动 `translateY(∓100%)` | 220ms | `power2.out` | ⚠️ 拟合 133–267ms 取中值 |
| 回弹变体（01/07） | 滚动到位后回弹 6% | 260ms | `cubic-bezier(.34,1.56,.64,1)` | ⚠️ 拟合 M2/M4 检测到过冲 |
| 按钮按压 | `scale(.92)` | 90ms | `ease` | ⚠️ 推断（配套补全） |
| 液滴汇入（02） | 小圆点 `translate` 飞入 240ms + 缩放 0→1 | 240ms | `power2.out` | ⚠️ 推断（画面观感） |
| 拉动加减（04） | 拖刻度 `--idx` 连续变化 | 跟手 0 | — | ⚠️ 推断（配套补全） |
| 长按加速（05） | 按住每 100ms 步进，环形进度填充 | 100ms/步 | linear | ⚠️ 推断（口播未提） |

- **触发源**：点击 −/+（04 为拖动刻度；05 为长按加速）；原片是逐屏自动演示（网页改成点击驱动 ⚠️ 改写）。
- **主时间轴**：数字变化 `220ms power2.out`；其余（按钮、液滴）都是分支反馈。
- **GSAP 翻译**：`gsap.to(digit,{y:"-1.15em",duration:.22,ease:"power2.out"})`；回弹 `ease:"back.out(1.2)"`。
- **Motion 翻译**：`{duration:.22,ease:[0.25,0.46,0.45,0.94]}`；回弹 `{type:"spring",stiffness:260,damping:16,mass:1}`（二选一）。
- **hover / 反馈规则**：`:active scale(.92)`；`:focus-visible` 2px 环；数字更新用 `aria-live="polite"`。
- **prefers-reduced-motion 降级**：数字直接替换，无滚轮/无过冲；焦点环保留。

## 6. 文案节奏

- 标题/方案名 3–5 字：回弹滚字、液滴汇入、机械翻页、拉动加减、长按加速、侧边跷板、层叠计数、点阵跳字、伸缩胶囊、玻璃游标。
- 步进器旁无需说明文字；必要时 `aria-label="数量"`。
- 不要把说明文字塞进步进器内部。

## 7. 别抄的部分

- **十种变体全塞进一个控件**：一次只用一种；每加一种就多一份 220ms 的噪音。
- **原片配色/字体/品牌名**：浅灰 + 深字是通用介质，可换自己的 token。
- **视频里的逐屏自动演示节奏**：网页不做自动切换，改为用户点击。
- **重排布局做数字动画**：不要用 `innerText` 直接替换加 CSS bounce；用位移 + overflow 遮罩。

## 8. 适用 / 不适用

- **适用**：购物车数量、票数加减、步骤计数、互动 H5 数值展示、计步/积分控件。
- **不适用**：需要瞬时精确输入的大数字（直接用 `<input type="number">`）、高频连续调参的滑块（用 range）、十种变体同屏展示的发布页（改用它当素材集）。

## 9. 给 AI 的提示词

> 做一个「− 数字 +」步进器（44px 圆形加减按钮 + 32px 等宽数字），数字变化用位移+overflow 遮罩：点击 + 时旧数字 `translateY(-100%)`、新数字从下滚入，220ms `cubic-bezier(.25,.46,.45,.94)`；「回弹」变体加 6% 过冲 `cubic-bezier(.34,1.56,.64,1)`。加减按钮按 `scale(.92)` 90ms，`:focus-visible` 2px 焦点环，`aria-live="polite"`。一次只实现一种变体（默认回弹滚字），不要用十种变体堆在一起；`prefers-reduced-motion: reduce` 下直接换数字不做滚轮。

## 10. 模板

同目录 `counter-stepper-motions.html`（零依赖单文件：默认回弹滚字 + 可切「伸缩胶囊 / 液滴汇入」三种变体）。
