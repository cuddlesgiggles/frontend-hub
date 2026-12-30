---
name: "水滴开关（按压-拖拽-回弹）"
slug: "liquid-droplet-switch"
kind: motion
source: "https://www.douyin.com/video/7723521660628277673"
source_type: video
transferability: interaction-mechanism
related_sources:
  - "https://v.douyin.com/vMXnEdM1DGM/"
author: cuddles
created: 2026-12-30
tags: ["开关", "拖拽", "弹簧", "液体", "物理"]
when_to_use: "做按压变形、拖拽时上层滞后的开关或滑块控件时"
summary: "水滴开关心跳式交互：按下水滴摊开（压扁）→ 拖拽时底层先走、上层慢半拍（相位滞后）→ 松手后以 1–2 个衰减周期的弹簧过冲晃动，停在目标侧；用 SVG/CSS 近似，不依赖 Blender"
template: "liquid-droplet-switch.html"
---

# 配方 · 水滴开关（按压-拖拽-回弹）

## 0. 一句话

一颗可以按、拖、松手的水滴开关：按下去摊开，向右拖时底层先走、上层慢半拍，松手后晃两下停到另一侧——机制落在 web 里就是一个带阶段滞后的弹簧滑块。

## 1. 可迁移的设计决策

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | 两层结构：底座轨道 + 水滴滑块 | 轨道是浅色胶囊凹槽（`border-radius:999px`）；滑块是绝对定位的圆角胶囊（`transform: translateX(var(--x))`） | 拖拽只改 `--x`，不碰 layout；轨道和滑块职责清楚 | `.track` + `.droplet{left:0;transform:translateX(var(--x))}` |
| 2 | 按下时「摊开」——缩放比做形变 | `scaleX(1.08) scaleY(.82)`，约 120ms | 压扁 = 视觉上的「水滴被按下去」，比单纯变暗更有触感 | `.droplet:active` 或 pointerdown 时 `.is-pressed` |
| 3 | 拖拽相位滞后：底层先走、上层慢半拍 | 拖拽变量分两份：`--x-base` 跟随 pointer 实时（0ms），`--x-top` 用 70–90ms 的 `cubic-bezier(.22,1,.36,1)` 延迟跟随；高光/液面用 `--x-top` | 同一物体内部不同层不同步 → 产生「流体」错觉；这也是拖拽肉感的来源（作者原话「底下先走，上面会慢半拍」） | 滑块内放一层 `.droplet__gloss`，`transform: translateX(calc(var(--x-top) - var(--x-base)))` 抵消主位移 |
| 4 | 松手回弹：弹簧 + 1–2 个衰减周期 | 回弹用 `cubic-bezier(.34,1.56,.64,1)`（过冲 ~8–10%）或 Motion spring `stiffness:280,damping:20,mass:.9`；按到阈值就吸附到另一侧 | 作者原话「手都停了，它还会晃两下」——过冲是「物理感」的核心；无过冲就像滑块被硬切 | `--ease-spring:cubic-bezier(.34,1.56,.64,1)` |
| 5 | 吸附阈值 ~35% 行程 | 松手时 `offset > track * .35` 就切到对侧，否则弹回原侧 | 拖一点就翻会误触；拖大半还不翻会烦 | `if (drag > max * .35) side = !side` |
| 6 | 写实用 CSS/SVG 近似，不追 Blender | 滑块用径向渐变 + 内阴影 + 顶部高光（`::before` 小白斑）；凹槽用内阴影（`box-shadow: inset ...`）；不用 WebGL / 3D 流体 | 原片是 Blender 渲染的 3D 水滴，Web 里逐像素复刻成本高且低端机必卡 | 两层渐变 + 1 个高光点即可 |
| 7 | 键盘/状态可访问 | 继续用真 `<button role="switch" aria-checked>` 包住整个控件，空格/回车切换（无拖拽也可用） | 自定义开关也要可达：键盘用户能切，读屏能读 | 外包 `<button role="switch">`；pointer 事件只叠在视觉层 |
| 8 | reduced-motion：不摊开、不回弹 | 只保留 150ms 颜色/位置终态切换；关掉 scale、translate 过渡与回弹 | 前庭敏感用户对过冲最敏感 | `@media (prefers-reduced-motion: reduce){ *{transition:none!important} }` |

## 2. Design tokens

```css
:root{
  --bg:#D8D2CB;            /* 实测浅米色底 */
  --track:#2C3F12;         /* 实测深绿苔藓色（凹槽） */
  --track-2:#A2A59D;       /* 实测：凹槽内阴影灰绿 */
  --gloss:#FFFFFF;
  --ink:#1E1E1E;
  --radius-pill:999px;
  --track-w:220px;
  --track-h:64px;
  --thumb:56px;
  --x:0;                   /* 0 → 1 行程 */
  --dur-press:120ms;
  --dur-drag-lag:80ms;
  --dur-release:420ms;
  --ease-lag:cubic-bezier(.22,1,.36,1);
  --ease-spring:cubic-bezier(.34,1.56,.64,1);
}
```

**字阶**：演示字幕 13–15px；标签（「摊开 / 滑后 / 回弹」）12px。
**背景降级**：原片是浅米色纸纹底 + 苔藓写实材质。Web 用 `#D8D2CB` 平底 + `radial-gradient` 微暗角即可；凹槽用深绿 `#2C3F12` + 内阴影模拟，不用贴图。

## 3. 版式骨架

```
单屏演示（居中）：
  ├ 顶部：「这个开关怎么做的？」小标题（可选）
  ├ 中央：胶囊凹槽轨道（220×64）+ 水滴滑块（56×56）
  ├ 状态字幕：「摊开 / 滑后 / 回弹」跟着阶段切换
  └ 留白：屏幕 60% 都是空气
```

## 4. 组件配方（motion 核心组件与状态类，6 个）

```css
/* 1. 开关外框（真正的 button，可键盘操作） */
.droplet-switch{position:relative;width:var(--track-w);height:var(--track-h);
  border-radius:var(--radius-pill);border:0;padding:0;cursor:pointer;
  background:var(--track);box-shadow:inset 0 6px 18px rgba(0,0,0,.45),
  inset 0 -2px 4px rgba(255,255,255,.08)}

/* 2. 水滴滑块（位移 + 按下形变都走 transform） */
.droplet{position:absolute;top:4px;left:4px;width:var(--thumb);height:var(--thumb);
  border-radius:50%;background:radial-gradient(circle at 35% 28%,#fff 0,#dff3c8 18%,
  #86b558 55%,#2c4a1a 100%);
  transform:translateX(calc(var(--x) * (var(--track-w) - var(--thumb) - 8px)))
            scale(var(--press,1));
  transition:transform var(--dur-release) var(--ease-spring)}

/* 3. 按下摊开（分两次 scale） */
.droplet.is-pressed{--press:1; scale:1.08 .82}

/* 4. 拖拽中取消过渡（跟手），由 JS 设 --x */
.dragging .droplet{transition:none}

/* 5. 顶部高光（慢半拍的那一层） */
.droplet__gloss{position:absolute;left:12px;top:8px;width:18px;height:10px;border-radius:50%;
  background:rgba(255,255,255,.7);filter:blur(1px);
  transform:translateX(var(--lag-x,0px));
  transition:transform var(--dur-drag-lag) var(--ease-lag)}

/* 6. 状态字幕 + reduced-motion */
.state-label{font:13px/1.4 system-ui;color:var(--ink);text-align:center}
@media (prefers-reduced-motion: reduce){
  .droplet,.droplet__gloss{transition:none !important}
  .droplet{scale:1 !important}
}
```

## 5. 动效系统（只留一条主时间轴）

| 阶段 | 属性变化 | 时长 | 缓动 | 证据 |
|---|---|---|---|---|
| 按下 | `scale(1.08, .82)`（摊开）；松手还原 | 120ms | `ease-out` | ✅ 口播 + ⚠️ 参数推断（「手一按水滴就摊开了」，无 ms） |
| 拖拽跟手 | `--x` 随 pointer；`--lag-x` 晚 80ms 跟随 | 0 / 80ms | `cubic-bezier(.22,1,.36,1)` | ✅ 口播「底下先走，上面会慢半拍」；⚠️ 80ms 为推断 |
| 松手吸附 | `--x: 0↔1` 到目标侧 | 420ms | `cubic-bezier(.34,1.56,.64,1)`（过冲 ~10%，回晃 1–2 次） | ✅ 口播「手都停了，它还会晃两下」+ ⚠️ 光流 M6 检测到过冲 |
| 松手未过阈 | `--x` 弹回原侧 | 300ms | 同上 | ⚠️ 推断（配套补全） |

- **触发源**：`pointerdown`（按下）→ `pointermove`（拖）→ `pointerup`（松手）；键盘 `Space/Enter` 直接切到对侧。
- **主时间轴**：一条：**松手 420ms 弹簧**；按下与拖拽滞后是它的前置分支。
- **GSAP 翻译**：`gsap.to(sw,{ "--x": 1, duration:.42, ease:"back.out(1.2)" })`（或 `elastic.out(1,0.5)` 给更明显晃动）。
- **Motion 翻译**：`{type:"spring", stiffness:280, damping:20, mass:.9}`（过冲约 8%，恰好「晃两下」）。
- **hover / 反馈规则**：`:focus-visible` 2px 白色焦点环；`aria-checked` 随状态切。
- **prefers-reduced-motion 降级**：无摊开、无滞后、无回弹，直接换侧（或 opacity 150ms）。

## 6. 文案节奏

- 标题用问句：「这个开关怎么做的？」（原片口播的开场）。
- 三阶段字幕各 2 字：摊开 / 滑后 / 回弹。
- 不要给控件写长说明书；开关语义用 `aria-label="声音开关"` 之类。

## 7. 别抄的部分

- **Blender 渲染管线**：原片是 Image2 概念图 → Codex 写 Blender 脚本 → 3D 渲染，网页不要照这个流程，也不要做 WebGL 流体求解器。
- **苔藓写实贴图 / 水滴内部反射 / 反射高光**：贴图与渲染资产是作者的，换成纯 CSS 渐变。
- **原片口播与下期预告**：是视频包装，不是界面内容。
- **不要承诺「水滴内部物理」**：顶多做到 0.5s 的弹簧返回，过度模拟会拖慢交互。

## 8. 适用 / 不适用

- **适用**：设置页开关（声音/勿扰/省电）、滑块式切换、品牌互动 H5 的小彩蛋控件、需要触感的高端控件演示页。
- **不适用**：高频操作的表单开关（报错弹窗/支付确认等需要瞬时反馈的场合）、需要严格无障碍的表单系统（有 `role=switch` 原语更稳）、性能受限的低端设备。

## 9. 给 AI 的提示词

> 做一个「水滴开关」：`button role="switch"` 胶囊轨道（220×64，深绿 #2C3F12 内阴影）+ 圆形水滴滑块（56px，径向渐变 + 顶部高光）。交互：pointerdown 时滑块 `scale(1.08,.82)` 摊开（120ms）；拖拽时主滑块跟手（无过渡），顶部高光层延迟 80ms 跟随 `cubic-bezier(.22,1,.36,1)` 造成「底层先走、上层慢半拍」；松手时行程 ≥35% 则 `translateX` 切到对侧 420ms `cubic-bezier(.34,1.56,.64,1)`（过冲 8–10% 晃一下），否则回弹；键盘空格/回车也能切。必须写 `prefers-reduced-motion: reduce` 去掉所有 scale/过渡；不要用 WebGL 或图片贴图。

## 10. 模板

同目录 `liquid-droplet-switch.html`（零依赖单文件：SVG/CSS 水滴滑块 + pointer 拖拽 + 弹簧回弹 + 键盘切换 + reduced-motion 降级）。
