---
name: 我的配方名
slug: my-recipe
kind: site                   # site=网站设计系统 | motion=动效/交互配方 | hybrid=版式+动效
source: https://example.com/
source_type: web             # web | video | original
# related_sources: []        # 可选：同一核心机制的其它已观看佐证视频/页面
# transferability: web-native  # motion/video 类建议填：web-native | interaction-mechanism | motion-reel-only
author: cuddles
created: 2026-12-21
tags: [深色, 极简, 产品站]
when_to_use: 一句话：什么任务该选它
summary: 一句话气质描述（不堆形容词）
template: my-recipe.html     # 可选；写了就必须真实存在。不附模板则删掉本行
# 正式入库前不要保留 status: draft（hub_check.py lint-recipe 会拦截草稿）
---

# 配方 · 我的配方名（example.com）

> 提取对象：<https://example.com/> ｜ 提取日期：2026-12-21
> 可跑模板：`my-recipe.html`（可选，零依赖单文件；motion 类模板用 CSS / 原生 WAAPI 演示动效循环即可，不引 CDN）
> 定位：**J 类 · 用户自定义配方**，每次生成前自动出现在配方选择门（并入确认门 1 展示）。

## ⚠️ 提取边界

| 标记 | 含义 |
|---|---|
| ✅ **实测** | 真实 CSS 数值 / 计算样式 / 页面文案；或视频里的 `✅ 实测（画面采样）` / `✅ 实测（口播参数）` |
| ⚠️ **推断** | 按同一材质语言补的占位设计，或视频光流拟合（标 `⚠️ 推断（光流拟合）`），不是原站还原 |

**能确认的**：…
**没能确认的**：…（短视频来源默认注明「无原工程 CSS 源码，颜色为视频像素采样、触发条件含推断」）

## 0. 一句话

**…**

## 1. 可迁移的设计决策（5–8 条）

| # | 决策 | 具体做法 | 为什么成立 | 怎么抄 |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |

## 2. Design tokens

```css
:root{
  --bg:#…;
  --surface:#…;
  --text:#…;
  --text-2:#…;
  --brand:#…;
  --radius:…px;
  --dur-enter:360ms;
  --ease-enter:cubic-bezier(0.215,0.61,0.355,1);
  --sans:"PingFang SC","Microsoft YaHei",sans-serif;
}
```

**字阶**：…
**背景降级**：…

## 3. 版式骨架

```
（从上到下的区块清单 + 关键尺寸 + 节奏规律；motion 单效果配方可写「单屏舞台三层视觉锚点 + 触发态空间关系」）
```

## 4. 组件配方（site 8–12 个；motion 聚焦 4–8 个核心动效组件/状态类并注明）

```css
/* 按钮 / 卡片 / 输入 / 导航 / 状态类（.is-active / [data-state]）… 只给决定气质的那几行 */
```

## 5. 动效系统（只留一条主时间轴）

触发源 / 入场时长与缓动（标证据等级）/ stagger / 过冲或 spring 参数 / hover 规则 / GSAP 与 Motion 参数对照（实现时二选一）/ `prefers-reduced-motion` 降级

## 6. 文案节奏

eyebrow / 标题 / 副文 / 卡片 / CTA 的字数与句式规范

## 7. 别抄的部分

- …（视频来源必须写：剪辑后期伪交互、原片文案/音乐/字体/商标不搬运）

## 8. 适用 / 不适用

- **适用**：…
- **不适用**：…

## 9. 给 AI 的提示词

> 一段可直接粘进实现层的中文 prompt，含关键 token、动效触发与参数（指定唯一动效栈）、禁止项与 reduced-motion。

## 10. 模板（可选）

`my-recipe.html`：单文件、零外部依赖、移动端可用、`prefers-reduced-motion` 降级；文件头注释写「改哪三处换品牌」。
