# frontend-hub

前端任务枢纽 —— 所有前端任务的唯一入口路由器技能（WorkBuddy / zcode / dsh 通用）。

做页面 / 组件 / UI / 动效 / 原型 / 设计评审前先加载它：先输出能力清单 → 依赖预检（缺技能就引导安装）→ 按任务裁出唯一的能力组合（强制互斥，防审美技能打架）→ 页面类任务走六步流水线（A–J 候选池 → 门 1 → 联网核实 → 三方向门 → 门 2 → 实现）。

## 安装

Windows（Git Bash）：

```bash
# WorkBuddy
git clone https://github.com/cuddlesgiggles/frontend-hub.git ~/.workbuddy/skills/frontend-hub

# zcode
git clone https://github.com/cuddlesgiggles/frontend-hub.git ~/.zcode/skills/frontend-hub

# dsh
git clone https://github.com/cuddlesgiggles/frontend-hub.git ~/.dsh/skills/frontend-hub
```

更新：`git -C ~/.workbuddy/skills/frontend-hub pull`

## 依赖

- **huashu-design v3.5.0+**（G0 方向提案，三方向门）—— 缺了会在依赖预检阶段提示，技能内附安装引导
- **h5-design-resources**（A–G 参考池）
- 可选：`pixso-oauth-mcp`（应用界面 D2C，未配置时自动跳过）。

## 目录

```
SKILL.md                              # 主规则（唯一入口路由）
_icon.png                             # 技能图标
references/
  frontend-search-sites.md            # H 类 8 站设计搜索集
  video-to-recipe.md                  # 短视频/抖音链接学习规范
  design-recipes/                     # J 类设计配方库（内置 01–03 + user/ 自定义配方）
    README.md                         # 配方库索引与提取规范
    8dks-glass-editorial.*            # 配方 01 深空玻璃产品站
    100b-paper-pack.*                 # 配方 02 纸感拟物抽卡页
    workrally-dark-ai-studio.*        # 配方 03 深色 AI 创作台
    user/                             # 用户自定义 site / motion / hybrid 配方
scripts/
  hub_check.py                        # 路由/配方/依赖预检校验
  video_ingest.py                     # 抖音/短视频链接证据化拆解
```

## 说明

- 本仓库内容来自 `~/.workbuddy/skills/frontend-hub`，原样镜像。
- 短视频学习配方（`references/design-recipes/user/`，来自抖音学习，每条附零依赖 HTML 模板）：底部导航十式微动效、六条交互定律 UI 自查、视觉对齐四步法、36 种微交互展示片结构、水滴开关、计数步进器十式、深底单一亮色 6 组配色。
- 市场提交包（扁平化后的 zip）由本地打包脚本生成，不在本仓库内。
