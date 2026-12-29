# 配方 01 · 深空玻璃产品站（8dks.com）

> 提取对象：<https://8dks.com/>（GreenTide / GT远程 / 青滕手柄 的产品矩阵官网）
> 提取方式：2026-12-02 直接读线上产物 —— `index.html` 53 KB、`main.css` 86 KB、延迟加载的 WebGL `engine` chunk 123 KB，数字均来自真实样式表，非目测。
> 定位：**J 类 · 本机设计配方**，供 `frontend-hub` 阶段 0 的 **R 组（参考方向）** 取用。可跑模板见 `8dks-glass-editorial.html`。

---

## 0. 一句话

**把"工具软件/硬件的参数感"装进"深空黑 + 单层玻璃 + 流体渐变"的壳里：一屏只说一个主张，巨型排印负责说话，其余信息全部退到暗部；颜色只从一个 `--tier` 变量流出来；动效只有一条时间轴。**

它不是"炫技型官网"（没有滚动钉住、没有视差堆叠、没有 3D 转场），而是**克制型高客单产品站**：靠字号、留白、玻璃精度和文案密度撑住"贵"，而不是靠动画数量。

---

## 1. 七个可迁移的设计决策

| # | 决策 | 具体数字 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | **首屏只放主张，证据放第二屏** | 首屏 = eyebrow + 2 行 h1 + 1 段 lead + 3 个按钮 + 4 个 stat；`min-height:100svh`，内容 `align-items:flex-end`（贴底），上方 40% 留白交给视觉 | 首屏的对手是"3 秒判断"，任何多一行解释都在稀释主张 | 首屏元素数硬性 ≤ 8；h1 两行、第二行渐变；stats 用竖线分隔放基线 |
| 2 | **一个变量管一整套品牌色** | `[data-tier]` 只改 `--tier-c / --tier-ink / --tier-grad` 三个量，7 个产品各一条渐变，骨架完全复用（`4 列 × 2 行` 矩阵，首卡 `grid-column:span 2`） | 多产品矩阵最难的不是做 6 个页面，而是让 6 个产品"同族不同色"；换色不换结构 | 在 `<section>` / `<article>` / `<button>` 上挂 `data-tier`，内部只写 `var(--tier-*)`，禁止在组件里写死色值 |
| 3 | **玻璃只做一层，卡内不再套卡** | `--glass: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.015))` + `1px solid rgba(160,190,255,.11)` + `blur(16px) saturate(130%)` + `inset 0 1px 0 rgba(255,255,255,.07)` + `0 30px 70px -40px #000` | 双层玻璃必然糊：模糊叠加后底色不再可预测，文字对比度集体掉档 | 卡片里放的是文字、列表、按钮，**不放第二张玻璃卡**；需要分区用 `1px` 内分隔线 |
| 4 | **节奏靠间距分档，不靠分割线** | `.section` = `clamp(90px,12vw,170px)` 上下留白；`.container` = `width:85%` 且**不设 max-width**；标题块最大 `980px` 左对齐 | 深色底下每一条分割线都是一道"视觉噪音"，用留白分区更安静 | 全站只保留两处分隔：`footer` 顶部一条、FAQ 列表行间一条 |
| 5 | **动效只有一个主角** | h2 逐字入场：每个 `<span class="tk">` 拿到 `--dx =（字中心 − 行中心）× 0.085px`，配合 `filter:blur(10px)→0`、`transform` 1.45s `cubic-bezier(.2,.8,.2,1)` | 逐字"从中心散开→收拢清晰"读起来像**对焦**，比整体上浮高级一个量级，但只花 CSS | 只给 `h2` 用，别给 h1/正文/卡片复制；其余元素统一"上浮 46px + 淡入" |
| 6 | **文案：数字前置 + 一句人话 + 参数表兜底** | stat 4 个（免费 / 3 端 / 群控 / 直连）；产品卡 = 版本号（mono）+ 一句 40 字描述 + 4 条能力 + 更新时间 + 两个按钮 | 技术产品的信任来自"可核对的具体"，形容词一律不算 | 每个区块先写数字/单位，再写解释；FAQ 用用户原话提问（"要收费吗？能挂多少台？"） |
| 7 | **视觉槽优先于插画** | 左右交替 chapter 预留 `min-height: min(78vh,820px)` 的视觉槽，桌面端撑满半屏 | 产品站的说服力来自真实截图；没有截图时**宁可留一个明确的槽**，也不要生成抽象插画凑数 | 槽里放 16:10 真图 + `figcaption`；模板文件里用带说明的占位面板标出"图放这里" |

---

## 2. Design tokens（可直接粘）

```css
:root{
  /* 底 —— 三层深度，越靠前越亮 */
  --bg:#030509;
  --bg-1:rgba(12,18,32,.62);
  --bg-2:rgba(18,26,44,.70);
  --card:rgba(14,21,38,.50);
  --card-hover:rgba(22,32,56,.62);

  /* 边 —— 偏蓝的冷白，不用中性灰 */
  --border:rgba(160,190,255,.11);
  --border-strong:rgba(160,190,255,.20);

  /* 字 —— 三级就够，别再加第四级 */
  --text:#eef3ff;
  --text-dim:#aab6cf;
  --text-faint:#7f8ba6;

  /* 强调 —— 青→蓝→紫，一条主渐变覆盖 80% 场景 */
  --accent:#5eead4;
  --accent-2:#60a5fa;
  --accent-3:#a78bfa;
  --grad-tide:linear-gradient(100deg,#5eead4 0%,#60a5fa 48%,#a78bfa 100%);

  /* 玻璃与投影 */
  --glass:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.015));
  --glass-edge:inset 0 1px 0 rgba(255,255,255,.07);
  --shadow-soft:0 30px 80px -30px rgba(0,0,0,.8);

  --radius-lg:24px; --radius-md:16px; --radius-sm:10px;
  --header-h:68px;
  --ease:cubic-bezier(.2,.8,.2,1);
}
```

**字体**：`"Inter", -apple-system, "PingFang SC", "Microsoft YaHei"`；数字/版本号/步骤号一律 `"JetBrains Mono", ui-monospace`。
**字阶**（直接抄这套比例，不要自己另算）：

| 角色 | 值 | 备注 |
|---|---|---|
| Display / h1 | `clamp(48px,7.6vw,136px)` / lh 1.02 / ls -0.045em | 中文最多 9 字/行，>9 字就降一档 |
| Section h2 | `clamp(32px,4vw,64px)` / lh 1.1 | 配 `text-wrap:balance` |
| Chapter h2 | `clamp(30px,3.4vw,56px)` / lh 1.12 | 左右交替段落用 |
| Lead | `clamp(15.5px,1.25vw,19px)` / `--text-dim` / `max-width:46em` | 60–90 字 |
| 卡片 h3 | `18–24px` / 700 | 不用 800 |
| 正文 | `14–15px` / lh 1.7 / `--text-dim` | 深色底别用 13px 以下 |
| 小字 | `12.5–13.5px` / `--text-faint` | 版本号、更新时间 |

**Tier 渐变**（配色板，不是装饰）：`wall` 青→蓝、`moon` 冷白→靛、`remote` 橙→粉→紫、`lite` 黄→橙→粉、`gamepad` 淡紫→蓝→青、`legacy` 中性灰。每组都从浅色起、往冷色收，保证在 #030509 上都能亮起来。

**背景天空**（没有 WebGL 时的降级，也是模板默认）：

```css
background:
  radial-gradient(60% 50% at 75% 30%, rgba(59,130,246,.16), transparent 70%),
  radial-gradient(50% 40% at 15% 80%, rgba(20,184,166,.12), transparent 70%),
  radial-gradient(40% 40% at 50% 110%, rgba(139,92,246,.14), transparent 70%),
  #030509;
```

---

## 3. 版式骨架（首页实测 11 段）

| # | 区块 | 作用 | 关键尺寸 |
|---|---|---|---|
| 1 | 浮动胶囊导航 | 品牌 + 中心链接 + 右侧 CTA；`position:fixed; top:16px; width:85%`，`border-radius:20px` | 高 68px，`blur(12px) saturate(160%)` |
| 2 | Hero | 主张 + 3 按钮 + 4 stats + 滚动提示 | 100svh，贴底对齐；视觉槽 `top:6%;right:-2%;w:66%;h:80%` |
| 3 | 主推产品 chapter | 左文右图：tag + h2 + intro + 4 条勾选列表 | `min-height:min(78vh,820px)`，两栏 `1fr 1fr`，gap `5vw` |
| 4 | 能力网格 4×2 | 8 张卡说清"到底是什么" | gap 16px，卡内边距 `30px 26px` |
| 5 | 第二产品 chapter（反向） | 视觉在左、文在右 | 同上，`.rev` 换序 |
| 6 | 专题段（手柄） | 长文 + 4 条要点 | 复用一个 chapter 骨架 |
| 7 | 产品矩阵 6 卡 | 全家族 + 版本 + 下载 | 4 列，首卡 `span 2`，卡顶 2px 渐变条 |
| 8 | 对比表 | 一张表替掉 6 段解释 | `min-width:860px` + 横向滚动，首列 `nowrap` |
| 9 | 三步上手 | 降低"装不上"的顾虑 | 3 列，数字 56px 渐变 |
| 10 | FAQ | 收掉最后 7 个疑问 | 玻璃容器 `padding:8px 30px`，行间 1px |
| 11 | CTA band + footer | 收口 + 4 栏链接 | band `border-radius:32px`，双层径向渐变 |

**节奏规律**：`hero（满屏）→ 章节（78vh）→ 网格（自适应）→ 章节 → 网格 → 表 → 小卡 → 列表 → 收口`。
每两个"重"区块之间插一个"轻"区块（网格/表格/步骤），避免连续两屏都是大留白导致疲劳。

---

## 4. 组件配方（关键实现）

**浮动导航**：外壳透明，内层 `.nav-shell` 才是玻璃。滚动后只改 `background` 透明度与 `border-color`，不缩放、不隐藏。
```css
.site-header{position:fixed;top:16px;left:7.5%;width:85%;height:68px;z-index:1000}
.nav-shell{height:100%;border-radius:20px;padding:0 10px 0 22px;
  background:linear-gradient(180deg,#ffffff0d,#ffffff04),#080e1c29;
  border:1px solid rgba(170,200,255,.14);
  backdrop-filter:blur(12px) saturate(160%);
  box-shadow:0 20px 60px -30px #000, var(--glass-edge)}
```

**按钮**：胶囊 `height:50px`（小号 40px），一律玻璃底；只有主 CTA 用渐变 + 内高光，hover 上浮 2px（不是变色）。
```css
.btn{height:50px;padding:0 24px;border-radius:999px;background:#ffffff0b;
  border:1px solid var(--border-strong);backdrop-filter:blur(14px);box-shadow:var(--glass-edge)}
.btn-primary{color:#031018;background:linear-gradient(100deg,#6ef2dc,#6aaefc 52%,#b39cfb);
  box-shadow:0 14px 44px -14px #60a5fabf, inset 0 1px #ffffff8c}
```

**玻璃卡**（全站唯一卡片语言）：一层 glass + 1px 冷白边 + 上方 1px 高光；hover 只做 `-6px` 与 `border-color:#a0c8ff42`。
```css
.card{background:var(--glass),#0a0f1c6b;border:1px solid var(--border);
  border-radius:var(--radius-lg);backdrop-filter:blur(16px) saturate(130%);
  box-shadow:var(--glass-edge),0 30px 70px -40px #000}
```

**Tier 产品卡**：顶部 2px 渐变条 + 右上角 260px 径向光斑（`color-mix(--tier-c 22%)`）+ mono 版本号 + 4 条 `plist` + `margin-top:auto` 的 meta 行（把按钮压到卡底对齐）。

**对比表**：容器 `padding:6px` 包住表格（让圆角与边框之间有一圈呼吸），表头 13px 800，首列 700 `nowrap`，行 hover `#ffffff08`。

**FAQ**：容器是玻璃卡，内部只有 1px 分隔线；问题 18px 700，箭头旋转 + 变 `--accent`；答案 `max-width:80ch`。

**CTA band**：`border-radius:32px` + 右上蓝光 / 左下青光两层径向渐变叠在玻璃上，左侧标题右侧按钮，移动端转纵向。

---

## 5. 动效系统（全站只有这一条时间轴）

| 层 | 实现 | 参数 |
|---|---|---|
| 首屏 | 逐行 `translateY(110%) rotate(2deg)` → 0 | 1.3s，第二行延迟 .14s；lead .35s、CTA .5s、stats .65s 依次淡入上浮 |
| 区块入场 | IntersectionObserver（`threshold:.12`, `rootMargin:0 0 -40px 0`），加 `.in` | 位移 46px、1.1s 透明 / 1.2s 位移；子元素 `nth-child` 阶梯 .07s ×8 |
| 标题 | 逐字 `--dx` 散开 + `blur(10px)` → 0 | 1.45s，`--ease`；`--dx` 只算一次（resize 时 150ms 防抖重算） |
| 滚动 | Lenis `lerp:.085, wheelMultiplier:.95` | `prefers-reduced-motion` 命中时**不加载** |
| 进度条 | 顶部 2px，`scaleX` 随滚动 | 渐变 + `0 0 12px #60a5fac` 发光 |
| hover | 卡片 -6px / 按钮 -2px | .35–.5s，只动 transform 与 border |

**关键约束**：`html.js` 前缀门控（无 JS / 爬虫时内容默认可见）；`reveal` 只挂在区块容器上，**不要同时给容器和子元素都设 opacity**（源站为此专门写了 `.card-glass{opacity:1!important}` 打补丁，属于反面教材）。

---

## 6. 文案节奏（中文产品站可直接套）

- **eyebrow**：`主推 · 产品名 v1.17.13 · 免费 · 电脑数量不限`（身份 + 版本 + 商业模式，一行说完）
- **h1**：两行，第二行渐变；每行 ≤ 9 字，动词开头（"多台电脑，一屏看全 / 一起操作"）
- **lead**：60–90 字，四件事 —— 谁做的 / 是什么 / 怎么用 / 支持什么
- **stats**：2 字结论 + 5–8 字注脚（"免费 / 电脑数量不限"）
- **能力卡**：标题 3–5 字 + 40 字内解释，**禁止形容词**（"离线的灰掉，上线了自己亮起来"）
- **产品卡**：一句 40 字定位 + 4 条能力（每条 ≤ 18 字）+ 更新时间
- **FAQ**：用用户原话提问，答案里把关键词加粗（`**免费**`、`**数量不限**`）

---

## 7. 别抄的部分（踩坑清单）

1. **Three.js + Bloom 后处理**：`engine` chunk 123 KB、12 段着色器（含 `snoise`、`uMouse`、`uScroll`）、全屏 `EffectComposer`。视觉确实是加分项，但它是**成本项**：低端机掉帧、`prefers-reduced-motion` 要单独降级、首屏要多等一个 chunk。模板文件改用**纯 CSS 极光斑 + 细圆环**，视觉意图一致、体积为 0。
2. **136px 中文标题**：源站靠 `ls:-.045em` + `lh:1.02` 撑住拉丁字形；中文会在 1.02 行高下压字。配方模板把中文降到 `clamp(42px,7vw,96px)`、`lh:1.06`。
3. **4 列产品矩阵**：在 1024px 会断崖，必须 `1024→2 列`、`760→1 列`；首卡 `span 2` 在 1 列时必须复位。
4. **`backdrop-filter` 多层**：卡片里再开玻璃会糊且掉帧，最多一层。
5. **深色玻璃 + 低对比小字**：`--text-faint` 在 `#030509` 上约 3.2:1，只可用于 12px 以上的辅助信息，正文必须 `--text-dim` 起步。
6. **长表格**：`min-width:860px` + 横向滚动 + 首列 `sticky`（源站没做 sticky，是遗憾点）。

---

## 8. 适用 / 不适用

**适合**：工具软件 / 硬件 / 开发者产品官网、SaaS 营销页、多产品矩阵、下载中心、需要"贵一点、冷静一点"的技术品牌。
**不适合**：内容媒体与博客（信息密度不够）、电商详情页（转化组件缺失）、后台工作台（走 Refero / Preline UI）、需要浅色/亲和调性的消费品牌。

---

## 9. 给 AI 的提示词（可直接粘进实现层）

```
做一个深空玻璃产品站，规范如下，不要自由发挥：
底色 #030509，三层深度 bg-1/card/border 全部用冷白低透明度（border: rgba(160,190,255,.11)）；
文字三级 #eef3ff / #aab6cf / #7f8ba6；主渐变 linear-gradient(100deg,#5eead4,#60a5fa 48%,#a78bfa)。
版心 width:85%，不设 max-width；区块上下留白 clamp(90px,12vw,170px)；标题块最大 980px 左对齐。
首屏 100svh，内容贴底对齐，只放 eyebrow + 两行 h1（第二行渐变）+ 一段 lead + 3 个胶囊按钮 + 4 个竖线分隔的 stat。
卡片只有一种玻璃语言：顶部白 6%→1.5% 渐变 + 1px 冷白边 + blur(16px) saturate(130%) + inset 1px 高光，hover 只上浮 6px 并把边框提到 #a0c8ff42。
多产品用 [data-tier] 只切换 --tier-c/--tier-ink/--tier-grad，骨架不动。
动效只有一条：区块入场 46px 上浮 1.2s cubic-bezier(.2,.8,.2,1)，子元素 .07s 阶梯；h2 逐字（--dx 按字中心到行中心距离 ×0.085px）+ blur(10px)→0，1.45s。禁止再加视差/钉住/3D 转场。
中文 h1 每行 ≤ 9 字；文案数字前置，禁止形容词堆砌。
```

---

## 10. 关联

- 可跑模板：`./8dks-glass-editorial.html`（单文件、零依赖、含完整 token 与动效）
- 在 `frontend-hub/SKILL.md` 0.1 里登记为 **J 类 · 本机设计配方**，R 组可直接取用
- 同类竞品走向：要更冷更工程 → `ui-ux-pro-max` 的 dashboard 规范；要更暖更消费 → `frontend-design` token 系统
