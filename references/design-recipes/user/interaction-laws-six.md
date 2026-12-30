---
name: "六条交互定律 UI 自查"
slug: "interaction-laws-six"
kind: motion
source: "https://www.douyin.com/video/7713979320519101750"
source_type: video
transferability: interaction-mechanism
related_sources:
  - "https://v.douyin.com/EwGpnvLroso/"
author: cuddles
created: 2026-12-30
tags: ["交互法则", "可用性", "费茨定律", "热区", "表单"]
when_to_use: "做表单、按钮、选项列表或卡片时，按六条交互定律做一次 Before/After 自查"
summary: "6 条交互定律的前后对比自查清单：费茨定律放大主按钮、点击热区 24→44、希克定律选项 16→5、米勒定律 16 位数字 4 位分组、雅各布定律沿用熟悉布局、波斯特尔定律宽容日期输入"
template: "interaction-laws-six.html"
---

# 配方 · 六条交互定律 UI 自查

## 0. 一句话

六个可以用「做之前 / 做之后」一张卡片对照的 UI 自查开关：按钮够大、热区够宽、选项别多、长串分组、按习惯来、输入宽容。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 费茨定律：主操作按钮做大、次要操作做小 | 主按钮最小宽 240px / 高 ≥48px，弹窗主按钮占满整行（画面实测 Close 按钮由 96px 拉大到 318px） | 目标越大越快越不容易点偏；主 CTA 大幅降低误触 | 主 CTA `min-height:48px; width:100%` |
| 2 | 点击热区 ≥ 44×44，视觉图标可以小 | 24px 的爱心图标，热区用透明扩展区拉到 44×44（画面标注 hit area 24 → 44） | 手指肚约 44–48px，图标留白不是浪费 | `::before{content:"";position:absolute;inset:-10px}` 或 `min-width:44px;min-height:44px` |
| 3 | 希克定律：选项分治，先给最常用 5 个 | 16 个食物选项 → 先展示 5 个（Pasta/Ramen/Tacos/Sushi/其他），余下折叠进「更多」 | 决策时间随选项数对数上升；减少即时可见选项 | 首屏 ≤5，其余折叠；有默认值 |
| 4 | 米勒定律：长串信息分块 4 位 | 16 位数字 `4532015112830366` → `4532 0151 1283 0366` | 短期记忆约 7±2 组块，分块后从 16 个字符变成 4 组 | 卡号/手机号/序列号每 4 位加空格，`letter-spacing` 兜底 |
| 5 | 雅各布定律：沿用用户熟悉的界面惯例 | 乱序卡片 → 熟悉的「图 + 名 + 价 + 选中框」shop 布局 | 用户大部分认知来自其他产品，新布局要重新学 | 商品卡/表单/导航优先用行业既有 pattern |
| 6 | 波斯特尔定律：输入宽容，输出规范 | 日期输入接受 `15 Jan 2026` / `2026-01-15` / `Thursday, 15 January 2026` 等多种写法，提交时统一格式化 | 用户写法各异，宽容解析减少打回重填 | `inputmode` + 宽容解析函数；校验放在失焦后提示，别当场打断 |
| 7 | 六条定律不是动效，用「即时状态切换」实现 | 不做飞行/发光，靠尺寸/布局/文案变化立刻生效（0ms 或 ≤100ms 淡变） | 交互法则解决「好不好点、好不好懂」，不是炫技 | 无页面级动画；按压反馈 `scale(.98)` 100ms 即可 |

## 2. Design tokens

```css
:root{
  --bg:#F2F2F2;         /* 对照卡浅灰底 */
  --surface:#FFFFFF;
  --ink:#1C1C1E;
  --ink-2:#6B6B70;
  --line:#E0E0E3;
  --primary:#0A84FF;     /* 主 CTA 蓝（占位可换） */
  --danger:#FF3B30;
  --radius:16px;
  --tap-min:44px;
  --dur-feedback:100ms;
  --ease-out:cubic-bezier(0,0,.58,1);
}
```

**字阶**：对照标签 12px；卡片标题 16–18px；正文 14px；关键数字 24–28px；清单里的「318px / 24→44 / 16 个→5 个」直接印在卡片上以便对照。
**背景降级**：纯色浅灰卡片，无渐变无图片，CSS 直接实现。

## 3. 版式骨架

```
Before / After 对照卡（单卡）：
  ┌──────────────────────────┐
  │ ● 做之前 / ● 做之后（小胶囊标签）
  │ 演示区：真实控件（按钮 / 选项 / 输入框 / 卡片）
  │ 底部注释：数值变化（24→44 / 16 个选项→5 个）
  └──────────────────────────┘
6 条定律各一卡：两列网格或垂直排列。
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 主 CTA（费茨） */
.btn-primary{min-height:48px;padding:0 28px;border-radius:999px;background:var(--ink);
  color:#fff;font:600 16px/1 system-ui;border:0;cursor:pointer}
.btn-primary:active{transform:scale(.98)}

/* 2. 热区扩展（点击热区） */
.hit{position:relative;width:24px;height:24px;display:inline-grid;place-items:center}
.hit::before{content:"";position:absolute;inset:-10px;border-radius:50%}

/* 3. 选项列表（希克） */
.options{display:grid;gap:8px}
.options .opt{min-height:44px;border:1px solid var(--line);border-radius:12px;
  display:flex;align-items:center;padding:0 14px;background:#fff}
.options.collapsed .opt:nth-child(n+6){display:none}

/* 4. 分组数字（米勒） */
.card-number{font:600 18px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace;
  letter-spacing:.08em;word-spacing:.25em}

/* 5. 熟悉卡片（雅各布） */
.shop-card{display:grid;grid-template-columns:64px 1fr auto;gap:12px;padding:10px;
  border:1px solid var(--line);border-radius:12px;background:#fff}

/* 6. 宽容日期输入（波斯特尔） */
.date-input{min-height:44px;width:100%;border:1px solid var(--line);border-radius:10px;
  padding:0 12px;font:14px/1.2 system-ui}
.date-input:focus{outline:2px solid var(--primary);outline-offset:2px}

@media (prefers-reduced-motion: reduce){
  .btn-primary:active,.hit:active{transform:none !important}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 点击 / 触摸反馈 | `scale(1→.98)` | 100ms | `power1.out` | ⚠️ 推断（配套补全，原片无演示） |
| 校验通过 / 失败 | 边框色 + 小图标切换 | 150ms | `ease` | ⚠️ 推断（配套补全） |
| 其余 | 无动画（约束即时生效） | 0 | — | ✅ 画面观察（对比卡是静态） |

- **触发源**：点击 / 输入（不是滚动、不是自动）。原片是剪辑切换的对比卡，网页里做成可切换的 Before/After 状态。
- **GSAP 翻译**：不必须；若要点击回弹用 `gsap.to(btn,{scale:.98,duration:.1})`。
- **Motion 翻译**：`animate(btn,{scale:.98},{duration:.1})`；**非必须**，纯 CSS `:active` 足够。
- **hover / 反馈规则**：`:focus-visible` 必须有 2px 可见焦点环（`outline:2px solid var(--primary)`）。
- **prefers-reduced-motion 降级**：关闭 `:active` 缩放，保留焦点环。

## 6. 文案节奏

- 对照卡标签固定两个词：「做之前 / 做之后」，12px。
- 每条定律标题一行（费茨定律 / 点击热区 / 希克定律 / 米勒定律 / 雅各布定律 / 波斯特尔定律），**标题只写定律名，解释压在演示里**。
- 示例文案用中性短词（Close / 选项 / 日期），禁用「高级」「极致」这类形容词。

## 7. 别抄的部分

- **原片英文示例内容**：Pasta/Ramen/Tacos/Sushi 选项文本、示例卡号 `4532015112830366`、人物包装，都不必照搬；学的是「16→5」「4 位分组」的结构。
- **把定律当教条**：费茨定律不是「所有按钮无穷大」，只有主 CTA 放大；希克定律不是「选项越少越好」，而是「首屏 ≤5 个，其余可折叠」。
- **口播剪辑节奏**：教学视频每 5 秒切人像不是网页设计成分，不要做成页面自动轮播。

## 8. 适用 / 不适用

- **适用**：表单/弹窗设计评审、移动端触控 UI 走查、设计稿 Review 检查表、新人交互规范科普。
- **不适用**：高密度桌面专业工具（视频/3D 软件的复杂面板有自己的惯例，别用「≤5 选项」硬套）、纯展示装置页。

## 9. 给 AI 的提示词

> 按六条交互定律做一次 UI 自查，并输出 Before/After 两张对照卡：1) 费茨定律：主 CTA `min-height:48px;width:100%`，次按钮缩小；2) 点击热区：任何可点图标的命中区 ≥44×44（用 `::before{inset:-10px}` 扩热区）；3) 希克定律：首屏选项 ≤5 个，其余折叠进「更多」；4) 米勒定律：长数字每 4 位分组（`letter-spacing:.08em`）；5) 雅各布定律：卡片/表单/导航沿用熟悉的 pattern（图标 + 标题 + 辅助行）；6) 波斯特尔定律：日期输入宽容解析多种格式、提交时统一输出。不要加花哨动画；只保留 100ms `:active` 反馈和 `:focus-visible` 焦点环；必须含 `prefers-reduced-motion`。

## 10. 模板

同目录 `interaction-laws-six.html`（零依赖单文件，6 张 Before/After 对照卡，可切换「看修复」）。
