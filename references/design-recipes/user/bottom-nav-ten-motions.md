---
name: "底部导航十式微动效"
slug: "bottom-nav-ten-motions"
kind: motion
source: "https://www.douyin.com/video/7723205202513349938"
source_type: video
transferability: web-native
related_sources:
  - "https://v.douyin.com/QQOHb24Ulc0/"
author: cuddles
created: 2026-12-30
tags: ["动效", "底部导航", "Tab栏", "选中态", "微交互"]
when_to_use: "手机端底部导航或 Tab 栏需要选中态动效、想给图标栏加记忆点时"
summary: "10 种底部导航选中态方案共用一枚滑动指示器：底栏持有 index，点击后指示器 220ms power2.out 滑到目标项、选中项胶囊化并展开文字；十种方案只是指示器形态换皮"
template: "bottom-nav-ten-motions.html"
---

# 配方 · 底部导航十式微动效

## 0. 一句话

五个图标的胶囊底栏 + 一枚滑动指示器：点谁，指示器就滑到谁那里并变成对应形状（胶囊 / 圆岛 / 书签 / 透镜 / 墨滴），只有选中项显示文字，十种方案只是指示器形态的换皮。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 一枚指示器滑动，不是五项各自变色 | 底部栏挂 CSS 变量 `--i`（当前 index），指示器 `transform: translateX(calc(var(--i) * 100%))` | 一个元素负责「选中在哪」，颜色变化只做瞬时反馈，动效对象唯一、不会多头打架 | 底栏写 `--i`，指示器宽 = 1/5 栏宽 |
| 2 | 选中项双层变化：胶囊形状 + 反白文字 | 选中项底色 `#282432`、文字白色、label 从 `max-width:0` 展开到 `4em`；未选中只有 icon、灰 `#73838F` | 文字的展开=「我在哪」的二次确认；宽度动画比改字号顺滑 | `.tab .label{max-width:0;opacity:0}`；`.is-active .label{max-width:4em;opacity:1}` |
| 3 | 十种方案可抽象成「指示器形态」的换皮 | 伸缩标签 / 浮岛让位 / 弹线落点 / 磨砂透镜 / 翻面选中 / 环轨居中 / 抽屉书签 / 聚光追踪 / 双岛开合 / 墨滴相连 | 状态机完全一样（index 变化 → 指示器移动 → 旧项回收 / 新项展开），实现只需换一个 `.tab-indicator` 的样式变体 | 一个 `.tabbar` 状态机 + `data-variant` 控制指示器形态 |
| 4 | 主时间轴统一 180–260ms，缓动 `power2.out` | 指示器位移 220ms `cubic-bezier(.25,.46,.45,.94)`；文字展开同步 220ms；按压反馈 120ms `scale(.94)` | 拟合段 M1–M19 时长 133–300ms、水平向为主；220ms 是这段区间的稳定中值，体感跟手不拖 | `--dur-move:220ms; --ease-move:cubic-bezier(.25,.46,.45,.94)` |
| 5 | 过冲只在「浮岛 / 弹线落点」用 | `cubic-bezier(.34,1.56,.64,1)` ≈ 轻回弹 8%–10%，或 GSAP `back.out(1.2)` | 拟合 M18 检测到过冲（⚠️ 推断），这两式用弹簧感；其余保持单调 out，避免全栏抖动 | 只给浮岛/弹线指示器加 overshoot 曲线 |
| 6 | 尺寸：栏高 64px，指示器高 48px，图标 20px，圆角 999px | 底栏宽 `min(380px, 92vw)`，等分 5 列；上下 padding 8px | 5 项 + 48px 指示器仍留 8px 呼吸；手机触控目标 ≥ 44px 达成 | `height:48px; border-radius:999px; padding:8px` |
| 7 | 状态机：`setActive(i)` 立即落状态、动效不阻塞 | 点击先切 `is-active` / `--i`，CSS transition 负责过程；重复点同一项不重播 | 动效是装饰不是逻辑，状态先行保证任何时刻再点都响应 | 事件里只做：设置 `--i` + 切 class |
| 8 | `prefers-reduced-motion: reduce` 关位移 | 关掉 translate / 胶囊展开过渡，只保留 0ms 终态（或 ≤150ms 透明度） | 无障碍底线，系统开启减弱动效时必须可读 | `@media (prefers-reduced-motion: reduce){ *{transition:none!important} }` |

## 2. Design tokens

```css
:root{
  --bg:#F1F1F1;              /* 实测背景 */
  --surface:#F7F7F7;         /* 底栏面 */
  --ink:#282432;             /* 实测：深色胶囊 */
  --ink-2:#73838F;           /* 实测：未选中图标灰 */
  --ink-3:#DDE4ED;           /* 实测：浅灰面（磨砂变体用） */
  --line:#E9EAEC;            /* 实测：底栏描边 */
  --white:#FFFFFF;
  --radius-pill:999px;
  --tab-h:64px;
  --ind-h:48px;
  --dur-move:220ms;
  --ease-move:cubic-bezier(.25,.46,.45,.94);   /* power2.out */
  --dur-press:120ms;
  --ease-spring:cubic-bezier(.34,1.56,.64,1);  /* 轻过冲 8–10% */
}
```

**字阶**：label 11px / icon 20px（按 1440×1080 画面量测换算）；字号不用 clamp，因为底栏是固定高度控件。
**背景降级**：原片是浅灰 #F1F1F1 纯底，无 WebGL / 无光晕，CSS 直接平铺即可；磨砂透镜变体用 `backdrop-filter: blur(8px)`，低端设备可回退为半透明浅色圆片（不透明也可）。

## 3. 版式骨架

```
单屏（无整页内容）：
  ├ 顶部：小标题「10 种底部导航 UI」（20px，左对齐，距顶 32px）
  ├ 中部：留白 / 演示区（让底栏成为唯一视觉锚点）
  └ 底部：胶囊底栏（宽 min(380px, 92vw)，高 64px，距底 24px）
         └ 5 项等分：icon(20px) + 可选 label(11px)
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 底栏容器 */
.tabbar{position:relative;display:grid;grid-template-columns:repeat(5,1fr);
  width:min(380px,92vw);height:var(--tab-h);padding:8px;background:var(--surface);
  border:1px solid var(--line);border-radius:var(--radius-pill);
  box-shadow:0 8px 24px rgba(40,36,50,.08);--i:0}

/* 2. 滑动指示器（唯一动效对象） */
.tab-indicator{position:absolute;top:8px;left:8px;height:var(--ind-h);
  width:calc((100% - 16px) / 5);border-radius:var(--radius-pill);
  background:var(--ink);transform:translateX(calc(var(--i) * 100%));
  transition:transform var(--dur-move) var(--ease-move), width var(--dur-move) var(--ease-move)}
.tabbar[data-variant="island"] .tab-indicator{border-radius:50%;width:48px;
  left:calc(8px + var(--i) * ((100% - 16px - 48px) / 4));transform:translateY(-14px);
  transition-timing-function:var(--ease-spring)}

/* 3. Tab 项（点击目标 ≥ 44px） */
.tab{position:relative;z-index:1;display:flex;flex-direction:column;align-items:center;
  justify-content:center;gap:2px;min-height:48px;border:0;background:none;color:var(--ink-2);
  font:inherit;cursor:pointer;transition:color 160ms ease, transform var(--dur-press) ease}
.tab:active{transform:scale(.94)}
.tab.is-active{color:var(--white)}

/* 4. 选中项文字展开 */
.tab .label{font-size:11px;line-height:1;white-space:nowrap;max-width:0;opacity:0;overflow:hidden;
  transition:max-width var(--dur-move) var(--ease-move), opacity 160ms ease}
.tab.is-active .label{max-width:4em;opacity:1}

/* 5. 翻面/弹线等变体的指示器皮肤（示例两式） */
.tabbar[data-variant="flip"] .tab-indicator{border-radius:10px;background:#FFC83D}
.tabbar[data-variant="line"] .tab-indicator{top:auto;bottom:6px;height:3px;border-radius:2px;
  background:#E5484D;width:calc((100% - 16px) / 5);transform:translateX(calc(var(--i) * 100%)) scaleX(.5)}

/* 6. reduced-motion 终态 */
@media (prefers-reduced-motion: reduce){
  .tabbar *{transition:none !important; animation:none !important}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 点击 → 落状态 | `--i` 改变，`.is-active` 切换 | 0 | 立即 | ✅ 画面观察（状态先切） |
| 指示器滑动 | `translateX(0 → (i*100%))` | 220ms | `power2.out` | ⚠️ 推断（拟合 133–300ms 中值，水平向） |
| 文字展开 / 收回 | `max-width:0 → 4em`、`opacity` | 220ms / 160ms | `power2.out` | ⚠️ 推断（同轴带出） |
| 按压反馈 | `scale(1 → .94)` | 120ms | `ease` | ⚠️ 推断（配套补全） |
| 浮岛 / 弹线过冲 | 指示器弹起 `translateY(-14px)` + 过冲 | 260ms | `cubic-bezier(.34,1.56,.64,1)` | ⚠️ 推断（拟合 M18 检测到过冲） |

- **触发源**：用户点击 tab（`click` / 键盘 Enter）。（原片为自动逐屏演示；「点击触发」是网页等价改写 ⚠️）
- **主时间轴**：`220ms power2.out` 一条；十种变体只改指示器皮肤（圆角 / 位置 / y 偏移 / 颜色），不动时间轴。
- **GSAP 翻译**：`gsap.to(ind,{x:i*w,duration:.22,ease:"power2.out"})`；浮岛用过冲时 `ease:"back.out(1.2)"`。
- **Motion 翻译**：`{duration:0.22, ease:[0.25,0.46,0.45,0.94]}`；浮岛用 `{type:"spring",stiffness:260,damping:16,mass:1}`（实现时 GSAP / Motion 二选一）。
- **hover / 反馈规则**：无 hover（移动端）；`:active` `scale(.94)`；不重复点同项不再播。
- **prefers-reduced-motion 降级**：关闭位移与过渡，指示器直接出现在目标项终态。

## 6. 文案节奏

- tab label 2 字为主（首页 / 时钟 / 消息 / 收藏 / 我的），只给选中项显示。
- 视频顶部标题：`10 种底部导航 UI`，7–10 字，一眼知道是合集；每屏底部编号 + 2–4 字方案名（伸缩标签 / 浮岛让位）。
- 不要写长句；tab 是控件不是文案区。

## 7. 别抄的部分

- **五套装 frame 与配色**：原片 icon 是通用线性图标，可换任何一套；配色由我们自己 token 决定，别照搬。
- **磨砂透镜的性能坑**：`backdrop-filter: blur()` 在低端安卓机上成本高，务必保留不透明回退样式。⚠️ 不学
- **剪辑节奏**：原片每 1–2 秒切一屏是展示片节奏，网页里 10 种变体不应同时出现在一个页面（一次只用 1 个方案）。
- **「全部同时动」**：不要给底栏加自动轮播/自动切换，选中态只由用户点击驱动。

## 8. 适用 / 不适用

- **适用**：手机端底部 TabBar（3–5 项）、优秀案例展示页、微交互作品集、App 壳的导航控件。
- **不适用**：桌面端主导航（hypertext 顶部 nav 不需要这种胶囊指示器）、tab 超过 6 项（等分变窄、触控目标不足 44px）、需要二级菜单/展开面板的复杂导航（换 H 类 Refero）。

## 9. 给 AI 的提示词

> 帮我做一个手机端底部导航（5 项），只用一门动效实现：底栏挂 `--i` 表示当前 index，绝对定位的指示器 `translateX(calc(var(--i) * 100%))` 在 220ms `cubic-bezier(.25,.46,.45,.94)` 下滑到目标项；选中项变深色胶囊（#282432）并展开 11px 白色文字，未选中的图标用 #738399 灰；底栏高 64px、指示器高 48px、圆角 999px、背景 #F7F7F7 描边 #E9EAEC；按压反馈 scale(.94) 120ms。不要用 GSAP 外的第二个动效库，不要自动轮播；必须写 `@media (prefers-reduced-motion: reduce)` 关掉过渡。配色与图标全部可换，不复制任何原片品牌素材。

## 10. 模板

同目录 `bottom-nav-ten-motions.html`（零依赖单文件，含 `pill` / `island` / `flip` / `line` 四个变体切换、改三处换品牌注释、reduced-motion 降级）。
