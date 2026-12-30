---
name: "深底单一亮色 6 组配色"
slug: "dark-base-single-accent"
kind: hybrid
source: "https://www.douyin.com/video/7713979040872320283"
source_type: video
transferability: web-native
related_sources:
  - "https://v.douyin.com/OqAeQkuhZJo/"
author: cuddles
created: 2026-12-30
tags: ["配色", "深色", "单一亮色", "设计系统"]
when_to_use: "选深色主题配色、只想让一个重点对象跳出来时"
summary: "6 组「深色打底 + 1 个辅助色 + 1 个点睛亮色」的网站配色：青蓝×洋红 / 沙丘×松石绿 / 黑×琥珀 / 棕×亮金 / 青柠×热粉 / 冰白×极光绿；核心规则是亮色只给一样东西提色"
template: "dark-base-single-accent.html"
---

# 配方 · 深底单一亮色 6 组配色

## 0. 一句话

深色打底、只留一样东西上亮色——6 组「深底 + 辅助色 + 点睛亮色」配色，亮色永远只用在一个对象上（主 CTA / 主角产品 / 标题字），别的地方一律收着。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 深色打底做三层（bg / surface / line） | 底色 `#0A0A0C` 起，卡片 `+6%` 亮度，描边 `rgba(255,255,255,.08)` | 深色页面无法靠投影分层，只能靠亮度差 + 描边 | `--bg / --surface / --line` 三个层级 |
| 2 | 亮色只给「一样东西」 | 全页只有 1 个元素用点睛亮色：主 CTA 或产品本体或 1 个关键字；其余全部黑白灰 | 作者口播原话：「亮色只是给一样东西提色用的」+「深色打底，只给一样东西上亮色」 | 检查全页 accent 出现次数 ≤1 处（视觉重音） |
| 3 | 一个辅助色负责「层次」，不负责「强调」 | 辅助色（如深褐、浅金）只做卡片边、次级标签、分隔线 | 亮色如果到处都是就失去了「跳出来」的能力 | 辅助色控制面积 < 15% |
| 4 | 6 组可直接抄的色板 | ① 黑 `#0A0A0C` + 青蓝 `#2BC4D9` + 洋红 `#E0247C` ② 沙丘 `#C9A063` + 深褐 `#4A2E1C` + 松石绿 `#2BB6A3` ③ 黑 `#0B0B0D` + 白 `#F5F1EA` + 琥珀 `#F5A623` ④ 咖啡棕 `#4B2E1E` + 浅金 `#D8B77A` + 亮金 `#FFD45C` ⑤ 青柠 `#C6F135` + 黑 `#0E0E0E` + 热粉 `#FF2F8F` ⑥ 黑 `#080B0C` + 冰白 `#E8F4F4` + 极光绿 `#3DFFA8` | 每组都是「深底 + 辅助 + 一点亮」，视觉逻辑统一，适合不同题材 | 6 组都写进模板的 `data-theme` 切换 |
| 5 | 对比度按 WCAG 检查，亮色文字/亮色底要过关 | 亮色只做纯色块/大标题时对比度 > 3:1；正文用 `#F5F1EA` 这类柔白 | 深色页面容易出现对比度不足，尤其灰色文字 | 正文用 `rgba(245,241,234,.72)` 以上 |
| 6 | 深色底不要纯黑 `#000000` | 用 `#080B0C`–`#0E0E0E` 带一点点冷暖倾向 | 纯黑会显得死板、且和纯白文字对比过强刺眼 | `--bg:#0A0A0C` |
| 7 | 亮色面积比例：70/25/5 | 底色 70%、辅助/中性 25%、亮色 5% 以内 | 亮色超过 5% 就不「点」了，变主色 | 检查 accent 面积 ≤ 5% |

## 2. Design tokens

```css
/* 通用结构：一份 token 结构 × 6 套色板 */
:root{
  --bg:#0A0A0C;
  --surface:#151517;
  --surface-2:#1D1D20;
  --line:rgba(255,255,255,.08);
  --ink:#F5F1EA;
  --ink-2:rgba(245,241,234,.62);
  --accent:#2BC4D9;        /* 唯一亮色：只给一个对象 */
  --accent-2:#E0247C;      /* 辅助色：只做次级层 */
  --radius:16px;
  --dur-fade:180ms;
  --ease-out:cubic-bezier(.25,.46,.45,.94);
}

/* 六组可选：把上面 4 个色值替换即可（⚠️ 近似色，来自画面色块与口播） */
[data-theme="cyan-magenta"]{--bg:#0A0A0C;--accent:#2BC4D9;--accent-2:#E0247C;--ink:#F5F1EA}
[data-theme="dune"]{--bg:#2A1D12;--accent:#2BB6A3;--accent-2:#C9A063;--ink:#F0E6D2}
[data-theme="amber"]{--bg:#0B0B0D;--accent:#F5A623;--accent-2:#F5F1EA;--ink:#F5F1EA}
[data-theme="gold"]{--bg:#2B1A10;--accent:#FFD45C;--accent-2:#D8B77A;--ink:#F6EBD6}
[data-theme="lime-pink"]{--bg:#0E0E0E;--accent:#FF2F8F;--accent-2:#C6F135;--ink:#F5F5F5}
[data-theme="aurora"]{--bg:#080B0C;--accent:#3DFFA8;--accent-2:#E8F4F4;--ink:#E8F4F4}
```

**字阶**：标题 40–64px / 正文 15–16px / 标签 12–13px，与配色无关，走同一套。
**背景降级**：纯色深底 + `radial-gradient` 轻微聚光，不用任何图片；无 WebGL 需求。

## 3. 版式骨架

```
首屏：左上小 logo → 居中大标题（亮色给 1 个词）→ 副文 → 1 个亮色 CTA
主体：3 格卡片（surface 层）—— 只允许 1 个卡片带亮色边框/亮色数字
底部：细小 footer（ink-2 灰）
原则：亮色元素全页只有一处明显重音
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 页面底 */
.page{background:var(--bg);color:var(--ink)}

/* 2. 卡片（surface + 描边，不加投影） */
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:24px}

/* 3. 唯一亮色主 CTA */
.cta{background:var(--accent);color:#0B0B0D;font-weight:700;border:0;
  border-radius:999px;padding:14px 28px;cursor:pointer;
  transition:filter var(--dur-fade) var(--ease-out)}
.cta:hover{filter:brightness(1.08)}

/* 4. 亮色文字高亮（只有一处） */
.hl{color:var(--accent)}

/* 5. 次级标签（辅助色） */
.tag{display:inline-block;padding:4px 10px;border-radius:999px;font-size:12px;
  color:var(--accent-2);border:1px solid color-mix(in srgb,var(--accent-2) 40%,transparent)}

/* 6. 主题切换演示 + reduced-motion */
.swatch{display:flex;gap:8px;flex-wrap:wrap}
.swatch button{border:1px solid var(--line);background:var(--surface);color:var(--ink);
  border-radius:999px;padding:6px 12px;cursor:pointer}
@media (prefers-reduced-motion: reduce){ .cta{transition:none !important} }
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 换主题 / hover | `filter:brightness` 或直接换色 | 180ms | `power2.out` | ⚠️ 推断（原片无动效，纯静态讲解） |
| 其余 | 无动效 | 0 | — | ✅ 画面观察 |

- **触发源**：配色展示页的切换按钮/滚动（原片为剪辑切换，无动效，网页可加 180ms 淡入）。
- **主时间轴**：`180ms` 颜色过渡一条，其余静态。
- **GSAP 翻译**：`gsap.to(root,{ "--accent":"#F5A623", duration:.18, ease:"power2.out" })`（可选，CSS 变量可直接过渡）。
- **Motion 翻译**：不需要；CSS `transition:background-color 180ms` 即可。
- **hover / 反馈规则**：CTA hover `brightness(1.08)`；`:focus-visible` 2px 亮色环。
- **prefers-reduced-motion 降级**：去掉颜色过渡，直接切换。

## 6. 文案节奏

- 主标题 6–12 字，亮色只点在一个词上（「**深色**打底，只给一样东西上**亮色**」式）。
- 卡片文案 ≤12 字；tag ≤4 字（辅助色）。
- 不要给每个色块配一大段解释——色板是视觉的，附一句用途即可。

## 7. 别抄的部分

- **原片网站示例的品牌 logo / 文案 / 截图**：只借配色逻辑，不搬运界面。
- **不要把 6 组色乱混**：一次只选一组（`data-theme` 互斥），不要把青蓝 + 琥珀 + 热粉同时用在一页。
- **亮色滥用**：超过 5% 面积就不是「点睛」；所有按钮都用亮色 = 没有重点。
- **对比度踩线**：亮色小字放浅色底、`#333` 灰字放深底都会翻车；用工具验 WCAG。

## 8. 适用 / 不适用

- **适用**：深色 landing / 产品页 / 海报式首屏 / 作品集封面 / 需要 1 个视觉焦点的任何深色主题。
- **不适用**：信息密集的后台/后台表格（亮色点睛会让注意力反复被拉走）、需要大量同权操作的流程页（没有「唯一重点」时这条规则会失效）。

## 9. 给 AI 的提示词

> 用「深色底 + 1 个辅助色 + 1 个点睛亮色」的规则给页面配色：底色 `#0A0A0C`、卡片 `#151517`、描边 `rgba(255,255,255,.08)`、正文 `#F5F1EA`；全页只允许一个亮色元素（主 CTA 或一个标题词），亮色面积 ≤5%；辅助色只做 tag/细线。可从我给的 6 组里选一组：青蓝#2BC4D9×洋红#E0247C / 沙丘#C9A063×松石绿#2BB6A3 / 黑#0B0B0D×琥珀#F5A623 / 咖啡棕#4B2E1E×亮金#FFD45C / 青柠#C6F135×热粉#FF2F8F / 黑#080B0C×极光绿#3DFFA8。不要用纯黑 #000，不要同时上两组亮色，必须有 `prefers-reduced-motion`。

## 10. 模板

同目录 `dark-base-single-accent.html`（零依赖单文件：6 组色板一键切换的深色首屏示例）。
