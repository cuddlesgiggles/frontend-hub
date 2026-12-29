# 用户自定义配方目录

> 这里放**你自己拆的配方**（不是内置 01–03），支持三种 `kind`：`site`（网站设计系统）、`motion`（动效/交互配方）、`hybrid`（版式+动效）。
> `frontend-hub` 在**每次生成前的 0.1.1 配方选择表**会自动扫描本目录，把这里每条 `*.md` 与内置 01–03 一起列进选择表（**并入确认门 1 一起确认**，不额外多问一轮）。
> **来源可以是网站实测，也可以是抖音 / 短视频链接拆解**：后者严格走 `SKILL.md` 的「短视频 / 抖音链接学习分支」与 `references/video-to-recipe.md`，先出证据包和 staging 草稿、看关键帧拼图复核、过 lint、经入库确认后才放进本目录。
> 放置位置：`~/.workbuddy/skills/frontend-hub/references/design-recipes/user/`

## 一条用户配方怎么放

1. 新建 `<slug>.md`（小写连字符，如 `linear-app.md`）；
2. 开头写 YAML 头（必填）：

```yaml
---
name: Linear 极简产品站
slug: linear-app
source: https://linear.app/
author: cuddles
created: 2026-12-21
tags: [深色, 极简, 产品站, 线性图标]
when_to_use: 开发者工具 / 项目管理系统官网、想要"安静但精确"的深色产品页
summary: 近黑底 + 细字重 + 极细分割线 + 单一紫蓝强调；图标只用 1.5px 线性
kind: site                 # site | motion | hybrid
source_type: web           # web | video | original
template: linear-app.html   # 可选
---
```

3. 正文照「十节」写：一句话 / 可迁移的设计决策 / Design tokens / 版式骨架 / 组件配方 / 动效系统 / 文案节奏 / 别抄的部分 / 适用与不适用 / 给 AI 的提示词；
4. （可选）附同名 `.html` 模板：单文件、零依赖、移动端可用、`prefers-reduced-motion` 降级，文件头注释写「改哪三处换品牌」；
5. 删掉草稿标记（如有 `status: draft` 必须删掉），运行 `python scripts/hub_check.py lint-recipe --file <本文件路径>` 确认退出码 0，再运行 `python scripts/hub_check.py recipes --update-index` 自动登记到上级 `README.md` 索引（脚本路径相对于技能根目录 `frontend-hub/`）。

## 选择门里会怎么用

- 选择表里以 `U1 / U2 …` 编号出现，非 `site` 类名字前带 `[motion]` / `[hybrid]` 提示，并由脚本自动检查十节完整性；
- 选中后作为用户点名的**语境约束**与 R 组「现实参照」候选（多选超出 2 个 R 槽时，其余融进具体方向卡并注明），遵守「借一层不借一身」与三方向门规则；动效参数在实现时翻译进唯一的 G3 动效家族；
- 如果你没选，就按你选的其它配方或「不用配方」走；
- 选择记录写入项目里的 `direction-approved.md`。

## 质量门槛

- 缺节 → 选择门里标 ⚠️ 不完整，仍可选但会提示；
- `source` 是别人的站 → 只描述设计系统，不搬运文案/图片/Logo/商标；
- 原创配方（自己定义风格）→ `source` 写「原创」，`tags` 与 `when_to_use` 要写清楚。
