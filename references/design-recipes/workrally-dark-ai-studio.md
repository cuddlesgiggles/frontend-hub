# 配方 03 · 深色 AI 创作台（workrally.qq.com）

> 提取对象：<https://workrally.qq.com/>（WorkRally · 腾讯专业影视 AI 创作平台）
> 提取日期：2026-12-21。可跑模板：`workrally-dark-ai-studio.html`（零依赖、单文件）。
> 定位：**J 类 · 本机设计配方**，供 `frontend-hub` 阶段 0 的 **R 组**取用。

---

## ⚠️ 提取边界（先看这个）

这个站是 **umi 单页应用 + 2.6MB 主 CSS（含 TDesign 全套组件变量）**：`curl` 拿到了完整 `umi.css` 与 23.9MB 主 JS，并用无头 Chromium 在 1440×900 下实测了计算样式与截图（`.build/workrally/home.png`）。

| 标记 | 含义 |
|---|---|
| ✅ **实测** | 计算样式 / CSS 变量 / 页面文案，可直接引用 |
| ⚠️ **推断** | 登录态后台、创作工作台、动效时序 —— 按同一材质语言补的**占位设计**，不是原站还原 |

**能确认的**：底色 `#060606`、无彩色品牌 `#000/#fff`、hero 字阶、胶囊 CTA 的四层内阴影、卡片 253×108 / 圆角 14 / 底部三段渐隐、chip 32px 胶囊、输入框结构、轮播舞台尺寸。
**没能确认的**：登录后工作台布局、生成过程的动效、登录弹窗。

> 结论：这套配方拿来学「**极暗底 + 无彩色品牌 + 白玻璃胶囊 + 一屏一主操作**」是够的；要 1:1 还原原站工作台，得登录后再抓一次。

---

## 0. 一句话

**整站压到 `#060606` 近黑，品牌色故意做成无彩色（`#000` / `#fff`）；唯一的彩色只出现在"超能按钮"的 青→紫→珊瑚 渐变条上；界面靠「白色 6%~8% 透明度 + 1px 内描边」叠出层次，主操作永远是一枚带顶部内高光的白色玻璃胶囊。**

---

## 1. 六条可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | **品牌色 = 无彩色** | TDesign 的 `--td-brand-color` 被覆盖成 `#000`（浅）/ `#fff`（深）；全站主按钮就是白底黑字 | 视频/图像创作平台里，界面越无色，作品缩略图越跳；把颜色留给内容 | 主按钮只用 白/黑 两档，强调色只留给「状态/徽标/超能动作」 |
| 2 | **深色不靠灰阶，靠"白透明度阶梯"** | `rgba(255,255,255,.04/.06/.08/.12/.16/.22)` 六级 + 1px `inset 0 0 0 1px rgba(255,255,255,.06~.08)` 内描边；没有一层厚阴影 | 暗底上厚阴影是脏的；内描边让每个面"浮起来"且不脏 | 所有面板 = 半透明白 + 1px 内描边；层级只改透明度不改色相 |
| 3 | **主操作是一枚"玻璃胶囊"** | 148×52、圆角 999px、`bg rgba(255,255,255,.08)` + `radial-gradient(130% 110% at 50% 0, rgba(255,255,255,.13), transparent 70%)` + `inset 0 1px 0 rgba(255,255,255,.14)` + `inset 0 0 0 1px rgba(255,255,255,.06)` | 四层叠出「顶部受光」的玻璃感，比纯色按钮贵但只贵 4 行 CSS | 大号操作一律胶囊 + 顶部高光；小号操作（chip）用同一套减半参数 |
| 4 | **卡片是"图 + 底部三段渐隐"** | 253×108、圆角 14px、`overflow:hidden`；图片上压 `linear-gradient(rgba(12,12,16,0) 44%, rgba(12,12,16,.37) 72%, rgba(12,12,16,.74) 100%)`，标题 15px/600 压在渐隐上 | 文字不另起一块，直接压在图的下三分之一，卡片就能密排 5 张不显乱 | 任何「缩略图 + 标题」卡片都套这条渐隐，标题白色 15/600，副标 12/60% 白 |
| 5 | **首屏的灵魂：居中「滚动大屏」+ 两侧露出侧卡** | hero 总高 511px（含 80px 顶栏）；**stage 371px**；中卡 **866×371、圆角 22px**、左右各露 **287px** 的相邻卡（压暗 + 缩放）；标题 `clamp(26px,2.5vw,38px)/700` 压在卡内底部 58px，副标 15.5px/72% 白；玻璃胶囊 CTA 148×52 骑在大卡下沿（`bottom:-26px`）；**指示条** 16×4→当前 40×4、圆角 4、白色 fill 3.5s linear 走完切下一张（原站约 6.5s，模板提速，改时同步 JS 的 DUR） | 创作平台首页不是官网，是「入口」：一张大图先建立情绪，侧卡暗示"还有更多"，指示条把等待时间变成可见的进度；用户来是为了马上输入 | 首屏不要放 3 个并列卖点；顺序固定：**滚动大屏（含 CTA）→ 指示条 → 快捷 chip → 大输入框 → 功能卡**；切换机制：hover 侧卡区域出现 16×32 箭头（opacity 0→.5→1，translate ±3px） |
| 6 | **胶囊 chip 是"快捷方式"不是标签** | 高 32px、999px、`bg rgba(255,255,255,.06)`、`inset 0 0 0 1px rgba(255,255,255,.08)`、字 13.5px / 66% 白；整行居中、右侧一个刷新图标 | 比下拉菜单少一次点击；视觉上像"贴纸"贴在大输入框上方，和输入框成为一组 | 快捷项一律 chip，不做 tab；超过 4 个就横向滚动 + 一个"换一批" |

---

## 2. Design tokens（✅ 实测）

```css
:root{
  /* 底与面（实测 --td-bg-color-page / container）*/
  --bg:#060606;            /* 页面底 */
  --surface:#1a1a1a;       /* 容器/输入区 */
  --surface-2:#1b1c21;     /* 卡底（--anime-color-gray-dark）*/
  --surface-3:#2b2d36;     /* 中灰（--anime-color-gray-middle）*/

  /* 白透明度阶梯（实测六级）*/
  --w4:rgba(255,255,255,.04);
  --w6:rgba(255,255,255,.06);
  --w8:rgba(255,255,255,.08);
  --w12:rgba(255,255,255,.12);
  --w16:rgba(255,255,255,.16);
  --w22:rgba(255,255,255,.22);

  /* 文字（实测 --td-text-color-primary / secondary / desc）*/
  --text:#ffffff;
  --text-2:rgba(255,255,255,.66);   /* 次级 / chip 字 */
  --text-3:rgba(255,255,255,.35);   /* 说明 */
  --text-4:#818598;                 /* --anime-color-gray-light */

  /* 描边（实测内描边）*/
  --line:rgba(255,255,255,.08);
  --line-2:rgba(255,255,255,.06);
  --border-dark:#191919;

  /* 品牌：无彩色 */
  --brand:#fff;            /* 深色主题下的品牌色 */
  --brand-ink:#000;        /* 品牌色上的字 */
  --brand-hover:#e6e6e6;

  /* 唯一彩色：超能按钮（实测 --anime-btn-super-background）*/
  --super-grad:linear-gradient(90deg,#00fcf2 0%,#00fcf2 10%,#7f53ff 50%,#ff7378 90%,#ff7378 100%);

  /* 圆角 */
  --r-card:14px;
  --r-box:8px;             /* --anime-box-radius */
  --r-img:4px;             /* --anime-image-radius */
  --r-pill:999px;

  /* 间距（实测）*/
  --page-pad:64px;         /* --anime-page-left-or-right-padding */
  --page-pad-y:24px;       /* --anime-page-top-or-bottom-padding */
  --gap:12px;              /* --anime-box-gap */

  /* 字体（实测）*/
  --sans:"PingFang SC","Microsoft YaHei","Arial Regular",-apple-system,sans-serif;
  --num:"DIN Alternate","DIN Medium",var(--sans);   /* 数字用 DIN，实测站内 din-medium */
}
```

**字阶（✅ 实测）**：hero 标题 `36px / 700 / lh 1.15 / ls -1.08px`；hero 副标 `15.5px / 400 / rgba(255,255,255,.72)`；卡片标题 `15px / 600`；chip `13.5px / 66% 白`；导航项 `12px`；正文 `12–13px`；大数字 `DIN`。

**背景降级**：原站 hero 背后是视频/图片轮播；没有素材时用 `radial-gradient(120% 90% at 50% 0%, rgba(255,255,255,.07), transparent 60%), #060606` + 极淡点阵（`radial-gradient(rgba(255,255,255,.10) 1px, transparent 1px)` / `background-size: 28px 28px` / 中段可见）即可。

---

## 3. 版式骨架（✅ 实测尺寸）

```
┌────────────────────────────────────────────────────────────┐
│ 顶栏 48px：Logo + 导航(12px) ·············· 图标 + 白色胶囊「登录」│  ← 透明/深底
├────────────────────────────────────────────────────────────┤
│  滚动大屏 stage 371px（hero 总高 511，含 80px 顶栏留白）      │
│   ┌──────┐  ┌────────────────────────────┐  ┌──────┐       │
│   │ 侧卡  │  │  中卡 866×371 圆角 22       │  │ 侧卡  │       │
│   │ 287px │  │  图 + 底部渐暗              │  │ 287px │       │
│   │ 压暗  │  │  标题 clamp(26,2.5vw,38)    │  │ 压暗  │       │
│   │缩放.96│  │  副标 15.5 / 72% 白          │  │缩放.96│       │
│   └──────┘  │  [ ▶ 立即参加 ] 148×52 骑下沿 │  └──────┘       │
│             └────────────────────────────┘                  │
│  ▬▬▬▬▬▬  指示条 16×4（当前 40×4）· fill 3.5s linear 走完切张  │
├────────────────────────────────────────────────────────────┤
│   [chip] [chip] [chip] [chip]  ⟳      高 32、居中一行          │
│  ┌──────────────────────────────────────────────┐          │
│  │ 说说你想拍的故事，或者选一个 Skill             │  圆角大框  │
│  │  ＋  Skill   专家   知识库         Auto  ↑   │          │
│  └──────────────────────────────────────────────┘          │
├────────────────────────────────────────────────────────────┤
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐              │
│  │ 253×108 卡片 ×5，圆角 14，底部渐隐，标题压图              │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘              │
└────────────────────────────────────────────────────────────┘
```

节奏规律：**重（滚动大屏 371）→ 轻（指示条 24）→ 轻（chip 行 32）→ 重（输入框）→ 密（5 张卡）**；每段之间 16–24px；页面左右 64px 安全边距。

**滚动大屏实测细节（精髓，别省）**：
- 中卡宽 `866px`（`--slide-w`），侧卡可见区 `287px`（`--side`），stage 高 `371px`（`--strip-h`），卡圆角 `22px`；侧卡 `opacity .42 + scale(.965)`，当前卡 `1 / scale(1)`；
- 卡片文字绝对定位在卡内 `bottom:58px`、宽 `calc(100% - 96px)`、居中；标题两行截断（`-webkit-line-clamp:2`），字 `min(clamp(26px,2.5vw,38px), max(22px, --slide-w/21))`；
- CTA 骑在 stage 下沿（`bottom:-26px`），`backdrop-filter: blur(20px) saturate(1.8)`，阴影 `inset 0 1px 0 rgba(255,255,255,.14), inset 0 0 0 1px rgba(255,255,255,.06), 0 0 20px rgba(255,255,255,.07)`；
- 指示条按钮 `height:24px; padding:0 3px`；条 `16×4` 圆角 4；当前 `40×4`；fill 白 `3.5s linear`（`animation: comic-hero-bar-fill`；原站约 6.5s，模板提速），`prefers-reduced-motion` 时直接 `scaleX(1)`；
- 左右箭头 `16×32`，默认 `opacity:0`，stage hover 时 `.5`，箭头区 hover 时 `1` 并 `translate ±3px`，`active` `scale(.92)`；
- ≤720px：侧卡与箭头隐藏，大卡铺满 `100vw`、圆角 0，标题 `max(18px, min(6vw, 22px))`，文字 `bottom:48px`。

---

## 4. 组件配方（✅ 实测）

```css
/* 1. 玻璃胶囊 CTA（实测 148×52） */
.cta{height:52px;padding:0 28px;border:0;border-radius:999px;cursor:pointer;
  background:radial-gradient(130% 110% at 50% 0,rgba(255,255,255,.13),rgba(0,0,0,0) 70%),rgba(255,255,255,.08);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14),inset 0 0 0 1px rgba(255,255,255,.06);
  color:#fff;font:600 16px/1 var(--sans);display:inline-flex;align-items:center;gap:8px}
.cta:hover{background:radial-gradient(130% 110% at 50% 0,rgba(255,255,255,.20),rgba(0,0,0,0) 70%),rgba(255,255,255,.12)}

/* 2. 胶囊 chip（实测 32 高） */
.chip{height:32px;padding:6px 13px;border-radius:999px;display:inline-flex;align-items:center;gap:6px;
  background:rgba(255,255,255,.06);box-shadow:inset 0 0 0 1px rgba(255,255,255,.08);
  color:rgba(255,255,255,.66);font-size:13.5px}
.chip:hover{background:rgba(255,255,255,.12);color:#fff}

/* 3. 功能卡（实测 253×108 / 圆角 14） */
.card{position:relative;border-radius:14px;overflow:hidden;background:var(--surface-2);aspect-ratio:253/108}
.card img,.card .media{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.card::after{content:"";position:absolute;inset:0;
  background:linear-gradient(rgba(12,12,16,0) 44%,rgba(12,12,16,.37) 72%,rgba(12,12,16,.74) 100%)}
.card .t{position:absolute;left:14px;bottom:12px;z-index:1;color:#fff;font-size:15px;font-weight:600}
.card .badge{position:absolute;top:10px;right:10px;z-index:1;font-size:11px;padding:2px 8px;border-radius:999px;
  background:rgba(0,0,0,.45);color:#fff}

/* 4. 大输入框（⚠️ 结构实测 / 具体圆角推断 16–20px） */
.composer{max-width:860px;margin:0 auto;border-radius:20px;background:var(--surface);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.06);padding:16px 16px 12px}
.composer .ph{color:rgba(255,255,255,.45);font-size:15px;padding:4px 6px 18px}
.composer .tools{display:flex;align-items:center;gap:10px;color:var(--text-2);font-size:12.5px}
.composer .send{margin-left:auto;width:36px;height:36px;border-radius:50%;border:0;
  background:rgba(255,255,255,.92);color:#000;display:grid;place-items:center;font-size:16px}

/* 5. 白色胶囊按钮（登录/主按钮，实测 #fff 底） */
.btn-white{height:32px;padding:0 16px;border-radius:999px;background:#fff;color:#000;font:600 12px/1 var(--sans);border:0}
.btn-white:hover{background:var(--brand-hover)}

/* 6. 内描边面板（通用面） */
.panel{background:var(--w6);border-radius:var(--r-box);box-shadow:inset 0 0 0 1px var(--line)}

/* 7. 超能按钮（唯一彩色，实测渐变） */
.btn-super{border:0;border-radius:999px;color:#060606;font-weight:700;
  background:var(--super-grad);padding:10px 20px}
```

---

## 5. 动效系统（✅ 实测）

**唯一一条时间轴：滚动大屏自动切换**（原站 `@keyframes comic-hero-bar-fill`）
- 指示条 fill：`3.5s linear forwards`（与 JS `DUR` 同步），`transform-origin: 0 50%`，`scaleX(0) → scaleX(1)`；走完即切下一张；
- 卡片切换：`transform` 平移 `.65s cubic-bezier(.22,1,.36,1)`；当前卡 `opacity 1 / scale 1`，侧卡 `.42 / .965`；
- 指示条宽度：`16px → 40px`，`.4s cubic-bezier(.22,1,.36,1)`；hover 背景 `22% → 35%` 白；
- 箭头：`opacity .2s` + `translate .26s cubic-bezier(.23,1,.32,1)`（±3px），`active scale(.92)`；
- 卡片/胶囊 hover：`transform: translateY(-2px)` 或背景透明度提升，150–180ms；
- `prefers-reduced-motion: reduce`：关闭自动切换与平移动画，fill 直接 `scaleX(1)`，当前卡不缩放。

> ⚠️ 原站背景是 WebGL（`hero__gl` canvas）驱动的视频/图片大屏；配方用 CSS 渐变等价降级，换成自己的图/视频时替换 `.slide .bg` 的 background 或塞 `<video>` 即可。

---

## 6. 文案节奏（✅ 实测）

- 大屏卡片：kicker 角标（全新上线 / 模型上新 / 全球首发，≤6 字）+ 标题（`产品名 + 版本 + 动作`，≤14 字，两行内）+ 副标（`能力点 ×3，逗号分隔`，≤24 字）；示例「和平精英 × WorkRally AI 视频共创大赛 / 以《和平精英》吃鸡社盔仔形象为灵感底色，让你的游戏脑洞真正上演」；
- CTA：`▶ 立即参加` / `▶ 立即体验`（动词，4 字）；
- chip：`名称 + 功能`，≤12 字（「RallyVideo 提示词润色」）；
- 卡片：标题 ≤8 字 + 副标 ≤12 字（「Motion Lab / 想到，就能一句话搓到」），右上角角标 `全新玩法 / 模型上新 / 精准可控`；
- 输入框 placeholder：一句口语（「说说你想拍的故事，或者选一个 Skill」）。

---

## 7. 别抄的部分

- **别抄 2.6MB CSS**：那里面塞了整套 TDesign 组件库，我们只要 20 个 token；
- **别抄轮播三连大图**：原站靠影视级素材撑场，没有素材时硬上会显得空 —— 用 `radial-gradient + 点阵` 降级；
- **别把 `#000` 品牌色直接搬到浅色页面**：`#000` 按钮在浅底上是重锤，浅色场景要换成 `#111` 且只给主按钮；
- **白色胶囊字对比度**：`rgba(255,255,255,.66)` 在 `#060606` 上约 9:1 够用，但 `--text-3`（.35）只适合 ≥14px 的辅助字；
- **输入框的"圆角 20px"是推断值**：原站输入区真实圆角未取到，按截图估 16–20px；
- **别让彩色超过 1 处**：整站唯一彩色是超能按钮渐变，其余彩色徽标只在必要处出现。

---

## 8. 适用 / 不适用

**适用**：AI 工具 / 创作平台首页、深色工作台入口、需要「一句话输入 + 快捷 chip + 功能卡」的启动页、录屏/视频类产品、希望界面让位给内容（视频/图片）的场景。

**不适用**：教育/政务/医疗类需要"亲和、可信、明亮"的界面（深底会显得冷）；信息密度高的后台表格（本配方卡片是"图卡"不是"数据卡"）；打印/文档类页面。

---

## 9. 给 AI 的提示词

> 按 WorkRally 深色创作台风格做一页：底色 `#060606`，容器 `#1a1a1a`，**品牌色用无彩色**（主按钮白底黑字 / 深底白字），层级全部用 `rgba(255,255,255,.04/.06/.08/.12/.16/.22)` + `inset 0 0 0 1px rgba(255,255,255,.06~.08)` 内描边，**不要外阴影**。首屏是**居中滚动大屏**（灵魂）：顶栏 48px 后留 80px，stage 高 371px、overflow hidden；中卡 866×371、圆角 22px，左右各露 287px 侧卡（opacity .42、scale .965、当前卡 1/1）；卡内底部 58px 居中放标题 `clamp(26px,2.5vw,38px)/700`（两行截断）与副标 15.5px/72% 白，卡底叠 `linear-gradient(180deg,transparent 32%, rgba(0,0,0,.5) 72%, rgba(0,0,0,.72))`；玻璃胶囊 CTA 148×52 骑在大卡下沿（`bottom:-26px`，`radial-gradient(130% 110% at 50% 0, rgba(255,255,255,.13), transparent 70%)` + `rgba(255,255,255,.08)` + `blur(20px) saturate(1.8)` + 两层 inset 1px 白描边）。下方指示条：16×4 圆角 4、当前 40×4，白色 fill 3.5s linear 走完切下一张（原站约 6.5s，模板提速，改时同步 JS 的 DUR）；stage 左右各 287px 宽的透明箭头区，hover 才显 16×32 白箭头（opacity 0→.5→1、translate ±3px）。再往下：一行 32px 胶囊 chip（bg `.06` 白 + inset 1px `.08` 白，字 13.5px 66% 白）、大圆角输入框（`#1a1a1a`，内嵌工具行 + 36px 白色圆形发送键）、5 张 253×108 圆角 14 的图卡（底部三段渐隐 `linear-gradient(rgba(12,12,16,0) 44%, rgba(12,12,16,.37) 72%, rgba(12,12,16,.74) 100%)`，标题 15/600 白压在图下）。字体 PingFang SC / Microsoft YaHei，数字用 DIN。禁止：大面积渐变背景、彩色主按钮（唯一彩色只允许用于「超能」按钮的 `linear-gradient(90deg,#00fcf2,#7f53ff 50%,#ff7378)`）、外投影、圆角超过 22px 的卡片、把大屏做成单张静态图。

---

## 10. 模板

`workrally-dark-ai-studio.html`：单文件、零依赖、1440 展示（响应式到 500px）、`prefers-reduced-motion` 降级。改三处换品牌：`:root` 的 `--bg/--surface`、hero 标题/副标、卡片文案与 `.media` 背景。
