#!/usr/bin/env python3
"""frontend-hub · 能力路由预检 + J 类配方选择表/校验工具。

子命令：
  scan-skills  按 SKILL.md frontmatter 的 name 扫描本机已装技能（兼容 `xxx__skillhub` 目录名）
  route-check  校验能力清单：G0/G1 互斥、各组配额、GSAP×Motion 互斥、技能总数、MCP 配额与依赖预检
  recipes      扫描内置 + 用户自定义配方，输出 0.1.1 选择门 Markdown 表；可校验十节结构并同步 README 索引
  lint-recipe  单独校验一条配方草稿（适合 scaffold 改写后、入库前调用）

纪律：
  - 路径用 __file__ / Path.home() 相对解析，不硬编码盘符；--mcp-config、--recipes-dir、--root 可覆盖。
  - 缺技能默认硬阻塞（退出码 1）；只有 JSON 里显式 `user_declined_install: true`（用户亲口说不装）才降级放行并给出必须写进能力清单的提示。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKILL_DIR = Path(os.path.dirname(os.path.abspath(__file__))).resolve().parent

GROUP_LABELS = {
    "g0": "方向提案(G0)", "g1": "审美(G1)", "g2": "实现(G2)",
    "g3": "动效(G3)", "g4": "审查(G4)", "g5": "载体(G5)",
}
NON_QUOTA_REFERENCE_SKILLS = {"h5-design-resources"}
DEMO_SKILLS = {"frontend-slides", "guizang-ppt-skill"}

REQUIRED_RECIPE_SECTIONS = [
    ("一句话", "0. 一句话"),
    ("可迁移的设计决策", "1. 可迁移的设计决策"),
    ("design tokens", "2. Design tokens"),
    ("版式骨架", "3. 版式骨架"),
    ("组件配方", "4. 组件配方"),
    ("动效系统", "5. 动效系统"),
    ("文案节奏", "6. 文案节奏"),
    ("别抄的部分", "7. 别抄的部分"),
    ("适用/不适用", "8. 适用 / 不适用"),
    ("给ai的提示词", "9. 给 AI 的提示词"),
]


def split_frontmatter(text: str) -> tuple[str | None, str]:
    norm = text.replace("\r\n", "\n")
    if not norm.startswith("---\n"):
        return None, norm
    end = re.search(r"\n---[ \t]*(?:\n|\Z)", norm[4:])
    if not end:
        return None, norm
    close_start = 4 + end.start()
    close_end = 4 + end.end()
    return norm[4:close_start], norm[close_end:]


def parse_skill_name(skill_md: Path) -> str | None:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    fm, _ = split_frontmatter(text)
    if fm is None:
        return None
    m = re.search(r"^name:\s*['\"]?([^'\"\n#]+?)['\"]?\s*$", fm, re.M)
    return m.group(1).strip() if m else None


def default_skill_roots() -> list[Path]:
    """WorkBuddy 会话可加载的用户技能根（~/.agents/skills 属跨 Agent 共享池，不默认算本会话可用）。"""
    home = Path.home()
    return [home / ".workbuddy" / "skills"]


def collect_installed_skills(extra_roots: list[Path], assume_available: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    seen_dirs: set[str] = set()
    for root in [*default_skill_roots(), *extra_roots]:
        try:
            children = list(root.iterdir())
        except Exception:
            continue
        for child in children:
            if child.name.startswith(".") or child.name.startswith("_archive"):
                continue
            smd = child / "SKILL.md"
            try:
                if not smd.is_file():
                    continue
                real = str(smd.resolve())
                if real in seen_dirs:
                    continue
                seen_dirs.add(real)
            except Exception:
                continue
            name = parse_skill_name(smd) or child.name
            found.setdefault(name, []).append(str(smd))
            # 目录别名也登记（例如 huashu-design__skillhub），但主键仍是 frontmatter name
            if child.name != name:
                found.setdefault(child.name, []).append(str(smd))
    for name in assume_available:
        if name and name not in found:
            found[name] = ["<session-skill-catalog / assume-available>"]
    return found


def load_mcp_servers(mcp_config: Path | None = None) -> dict[str, bool]:
    p = mcp_config or (Path.home() / ".workbuddy" / "mcp.json")
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        servers = data.get("mcpServers", {}) or {}
        return {str(k): not bool(v.get("disabled", False)) for k, v in servers.items() if isinstance(v, dict)}
    except Exception:
        return {}


def gsap_like(name: str) -> bool:
    return name.startswith("gsap")


def motion_like(name: str) -> bool:
    return name == "motion" or name.startswith("motion-") or name.startswith("framer-motion")


def spine_like(name: str) -> bool:
    return name.startswith("spine")


def cmd_scan_skills(args: argparse.Namespace) -> int:
    extra = [Path(p).expanduser().resolve() for p in args.root]
    found = collect_installed_skills(extra, args.assume_available)
    canonical = {k: v for k, v in sorted(found.items()) if not k.endswith("__skillhub")}
    out = {
        "canonical_count": len(canonical),
        "skills": canonical,
        "mcp_servers": load_mcp_servers(Path(args.mcp_config) if args.mcp_config else None),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def route_check(route: dict[str, Any], args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    errors: list[str] = []
    warnings: list[str] = []
    install_guide: list[dict[str, str]] = []

    groups_raw = route.get("groups", {}) or {}
    groups: dict[str, list[str]] = {}
    for g in GROUP_LABELS:
        val = groups_raw.get(g, []) or []
        if isinstance(val, str):
            val = [] if val in ("", "无", "none") else [val]
        groups[g] = list(dict.fromkeys(str(x) for x in val))

    # 1. 互斥与配额
    for g, limit in [("g0", 1), ("g1", 1), ("g2", 1), ("g4", 1), ("g5", 1)]:
        if len(groups[g]) > limit:
            errors.append(f"{GROUP_LABELS[g]} 数量 {len(groups[g])} 超过上限 {limit}：{groups[g]}")

    if groups["g0"] and groups["g1"]:
        errors.append(f"G0({groups['g0']}) 与 G1({groups['g1']}) 硬互斥，必须二选一或走纯工程分支双空。")
    if route.get("phase0") or route.get("require_g0"):
        if not groups["g0"] or groups["g1"]:
            errors.append("阶段 0 页面流水线要求 G0=huashu-design（1 个）且 G1=空。")
    if route.get("require_g1") and len(groups["g1"]) != 1:
        errors.append("require_g1=true 时 G1 恰好 1 个，G0=空。")
    if not groups["g0"] and not groups["g1"] and not route.get("phase0"):
        warnings.append("G0 与 G1 双空：仅用于应用界面规范/D2C/纯审查/小程序等工程分支；不得在此基础上另加审美技能，品味由设计稿 token 或现有页面规范约束。")

    for g, skills in groups.items():
        for s in skills:
            for g2, skills2 in groups.items():
                if g2 != g and s in skills2:
                    errors.append(f"技能 `{s}` 重复出现在多个组（{GROUP_LABELS[g]} 与 {GROUP_LABELS[g2]}）；huashu-design 只归属 G0。")

    g0 = groups["g0"]
    if g0 and g0[0] != "huashu-design":
        warnings.append(f"G0 当前唯一标准成员是 huashu-design，收到 {g0}，请确认它与本技能版本兼容。")
    if "huashu-design" in groups["g0"] and any(s in DEMO_SKILLS for s in groups["g5"]):
        errors.append("禁止 huashu-design 与 guizang-ppt-skill / frontend-slides 同时用于同一份演示。")

    # G3 动效家族互斥与 GSAP 件数
    g3 = groups["g3"]
    families = set()
    gsap_count = sum(1 for s in g3 if gsap_like(s))
    if gsap_count:
        families.add("GSAP")
    if any(motion_like(s) for s in g3):
        families.add("Motion")
    if any(spine_like(s) for s in g3):
        families.add("Spine")
    if len(families) > 1:
        errors.append(f"同一页面禁止混用多个动效栈：{sorted(families)}（{g3}）。同一任务只选一个动效家族。")
    if gsap_count > 2:
        errors.append(f"GSAP 八件套按需取 1–2 个，当前取了 {gsap_count} 个：{g3}")
    declared_stack = str(route.get("g3_stack", "") or "").lower()
    if declared_stack and len(families) == 1:
        fam = next(iter(families)).lower()
        if declared_stack in ("gsap", "motion") and declared_stack != fam:
            warnings.append(f"route.g3_stack={declared_stack} 与 G3 技能族 {fam} 不一致，按 G3 技能族执行。")

    # 重复规范调用 / 材质冲突的显式声明位
    refs_used = route.get("references_used", []) or []
    if "frontend-engineering" in groups["g2"] and ("frontend-patterns" in groups["g2"] or "frontend-patterns" in refs_used):
        errors.append("frontend-engineering 已内含前端规范，不要重复调用独立 frontend-patterns。")
    materials = route.get("material_languages", []) or []
    if "liquid-glass-design" in materials and len(set(materials)) > 1:
        errors.append(f"同一页面同时套用 liquid-glass 与另一套材质语言：{materials}")

    # 技能总数（资料不计）
    counted_skills: set[str] = set()
    for skills in groups.values():
        for s in skills:
            if s not in NON_QUOTA_REFERENCE_SKILLS:
                counted_skills.add(s)
    max_skills = int(route.get("max_skills", 4))
    if len(counted_skills) > max_skills:
        errors.append(f"能力技能总数 {len(counted_skills)} > {max_skills}：{sorted(counted_skills)}")

    # MCP 配额与二选一
    mcp_list = list(dict.fromkeys(str(m) for m in (route.get("mcp", []) or [])))
    max_mcp = int(route.get("max_mcp", 3))
    if len(mcp_list) > max_mcp:
        errors.append(f"MCP 数量 {len(mcp_list)} > {max_mcp}：{mcp_list}")
    mcp_cfg = load_mcp_servers(Path(args.mcp_config) if args.mcp_config else None)
    if "pixso-oauth-mcp" in mcp_list and "figma" in mcp_list:
        errors.append("pixso-oauth-mcp 与 figma 不得同时用于同一任务；稿子在哪个平台就挂哪个。")
    ds_mcp = route.get("design_source_mcp")
    if ds_mcp and ds_mcp not in mcp_list:
        warnings.append(f"design_source_mcp={ds_mcp} 未列入 mcp 数组，按未挂载处理。")
    unavailable_mcp = []
    for m in mcp_list:
        if mcp_cfg and (m not in mcp_cfg or not mcp_cfg.get(m, False)):
            unavailable_mcp.append(m)
            warnings.append(f"MCP `{m}` 未在本机 mcp.json 启用/配置 → 按降级规则处理并在能力清单写「未配置/未启用，本次不挂」；不临时改 mcp.json。")

    # 外部技能依赖预检（按 frontmatter name 判定）
    extra_roots = [Path(p).expanduser().resolve() for p in (args.root or [])]
    assume = list(route.get("assume_available", []) or []) + list(args.assume_available or [])
    installed = collect_installed_skills(extra_roots, assume)
    missing: list[dict[str, str]] = []
    for g, skills in groups.items():
        for s in skills:
            if s in NON_QUOTA_REFERENCE_SKILLS:
                continue
            if s not in installed:
                consequence = route.get("missing_consequence", {}).get(g, f"{GROUP_LABELS[g]} 环节无法正常加载，会退化成凭记忆执行") if isinstance(route.get("missing_consequence"), dict) else f"{GROUP_LABELS[g]} 环节无法正常加载"
                item = {"skill": s, "group": GROUP_LABELS[g], "consequence": str(consequence)}
                missing.append(item)
                install_guide.append({
                    "skill": s,
                    "action": f"WorkBuddy「技能 → 技能市场」搜 `{s}` 安装，或「添加技能 → 上传技能」导入 zip；装完开新会话生效。",
                })

    user_declined = bool(route.get("user_declined_install", False))
    blocked = False
    if missing and not user_declined:
        blocked = True
        errors.append(f"依赖预检未通过：{len(missing)} 个外部技能未安装，按 1.1 节必须列出缺口并停下引导安装；只有用户明确说「不装了」才允许降级。")
    elif missing and user_declined:
        warnings.append("用户已明确选择不安装：本次降级放行，必须在能力清单里逐项写明「X 未安装，本次改为从零实现/跳过该步」及影响。")

    ok = not errors and not blocked
    result = {
        "ok": ok,
        "blocked": blocked,
        "summary": {
            "skill_count_excluding_material_cards": len(counted_skills),
            "mcp_count": len(mcp_list),
            "g0_g1_state": "G0=1,G1=0" if groups["g0"] and not groups["g1"] else ("G0=0,G1=1" if groups["g1"] and not groups["g0"] else "G0=0,G1=0"),
            "g3_family": next(iter(families)) if len(families) == 1 else ("冲突" if len(families) > 1 else "无"),
            "missing_skills": [m["skill"] for m in missing],
            "unavailable_mcp": unavailable_mcp,
        },
        "missing_skills": missing,
        "install_guide": install_guide if missing and not user_declined else [],
        "errors": errors,
        "warnings": warnings,
    }
    return result, (0 if ok else 1)


def cmd_route_check(args: argparse.Namespace) -> int:
    if args.json_file:
        route = json.loads(Path(args.json_file).read_text(encoding="utf-8"))
    else:
        route = json.loads(sys.stdin.read() or "{}")
    result, code = route_check(route, args)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return code


def norm_heading(h: str) -> str:
    h = re.sub(r"^\s*\d+(?:\.\d+)*[.、]?\s*", "", h)
    return re.sub(r"\s+", "", h).lower()


def lint_recipe_file(md_path: Path) -> dict[str, Any]:
    warnings: list[str] = []
    errors: list[str] = []
    try:
        text = md_path.read_text(encoding="utf-8")
    except Exception as exc:
        return {"file": str(md_path), "ok": False, "meta": {}, "warnings": [], "errors": [f"读取失败: {exc}"]}

    fm_text, body = split_frontmatter(text)
    meta: dict[str, Any] = {}
    if fm_text is None:
        warnings.append("缺少 YAML frontmatter（name/tags/when_to_use 未声明）")
    else:
        try:
            import yaml
            loaded = yaml.safe_load(fm_text)
            if isinstance(loaded, dict):
                meta = loaded
            else:
                warnings.append("YAML frontmatter 解析结果不是键值对")
        except Exception as exc:
            warnings.append(f"YAML frontmatter 解析失败: {exc}")

    for field in ("name", "tags", "when_to_use"):
        if field not in meta or meta[field] in (None, "", []):
            warnings.append(f"frontmatter 缺少必填字段 `{field}`")
    if "tags" in meta and meta["tags"] is not None and not isinstance(meta["tags"], list):
        warnings.append("`tags` 应是 YAML 列表，如 [深色, 动效]")
    kind = str(meta.get("kind", "site") or "site")
    if kind not in ("site", "motion", "hybrid"):
        warnings.append(f"`kind` 非法值 `{kind}`（应为 site / motion / hybrid），按 site 处理")
        kind = "site"
    slug = str(meta.get("slug", "") or "")
    if slug and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        warnings.append(f"`slug` 非小写连字符格式：`{slug}`")

    headings = []
    for line in body.splitlines():
        m = re.match(r"^#{1,4}\s+(.+?)\s*$", line)
        if m:
            headings.append(norm_heading(m.group(1)))
    missing_sections = []
    for kw, label in REQUIRED_RECIPE_SECTIONS:
        target = norm_heading(kw)
        found = False
        for h in headings:
            if target == "一句话":
                if h == "一句话" or h.startswith("一句话（") or h.startswith("一句话:"):
                    found = True
            elif target == "适用/不适用":
                if "适用" in h and "不适用" in h:
                    found = True
            elif target in h:
                found = True
            if found:
                break
        if not found:
            missing_sections.append(label)
    if missing_sections:
        warnings.append("缺少十节中的章节：" + "、".join(missing_sections))

    template = str(meta.get("template", "") or "").strip()
    template_ok = True
    if template:
        tp = (md_path.parent / template).resolve()
        if not tp.is_file():
            template_ok = False
            warnings.append(f"声明的模板文件不存在：`{template}`")
    else:
        warnings.append("未附 HTML 模板（可只取 token/决策；motion 类配方允许后续补交互片段）")

    is_draft = meta.get("status") == "draft" or "待填" in str(meta.get("summary") or "") or body.count("…") >= 4
    if is_draft:
        warnings.append("仍是未转正草稿（status=draft 或存在大量 `…` / 待填占位）：须完成关键帧视觉复核并删除 `status: draft` 后再入库")

    complete_enough = (
        fm_text is not None
        and len(errors) == 0
        and not missing_sections
        and not is_draft
        and template_ok
        and "name" in meta
    )
    return {
        "file": str(md_path),
        "ok": complete_enough,
        "is_draft": is_draft,
        "incomplete": len(warnings) > 0,
        "meta": {
            "name": meta.get("name") or md_path.stem,
            "slug": meta.get("slug") or md_path.stem,
            "kind": kind,
            "source": meta.get("source") or "原创/未注明",
            "tags": meta.get("tags") if isinstance(meta.get("tags"), list) else [],
            "when_to_use": meta.get("when_to_use") or "（未填写适用场景）",
            "summary": meta.get("summary") or "",
            "template": template if template_ok else "",
        },
        "warnings": warnings,
        "errors": errors,
    }


def load_builtin_recipes(base: Path, refs_dir: Path) -> list[dict[str, Any]]:
    readme = base / "README.md" if (base / "README.md").is_file() else refs_dir / "design-recipes-index.md"
    out: list[dict[str, Any]] = []
    if not readme.is_file():
        return out
    text = readme.read_text(encoding="utf-8")
    when_map: dict[str, str] = {}
    for line in text.splitlines():
        m = re.search(r"^-\s*(.+?)\s*→\s*\*\*(\d+)\*\*", line)
        if m:
            when_map[m.group(2)] = m.group(1).strip()

    # 内置索引按 Markdown 表格列解析（6 列：# / 配方 / 原型来源 / 提取日期 / 模板 / 一句话）
    for line in text.splitlines():
        if not re.match(r"^\|\s*\d{2}\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        num = cells[0]
        m_name = re.search(r"\[([^\]]+)\]\(\./([^)]+)\)", cells[1])
        m_tmpl = re.search(r"\((?:\./)?([^)]+)\)", cells[4])
        if not m_name:
            continue
        name, md_rel = m_name.group(1), m_name.group(2)
        html_rel = m_tmpl.group(1) if m_tmpl else ""
        source_html = cells[2]
        summary = cells[5]
        md_path = base / md_rel if (base / md_rel).is_file() else refs_dir / Path(md_rel).name
        kind = "site"
        tags: list[str] = []
        when_to_use = when_map.get(num, summary)
        source_clean = re.sub(r"<([^>]+)>", r"\1", source_html).strip()
        if md_path.is_file():
            fm, _ = split_frontmatter(md_path.read_text(encoding="utf-8", errors="ignore"))
            if fm:
                try:
                    import yaml
                    y = yaml.safe_load(fm) or {}
                    kind = str(y.get("kind", kind))
                    tags = y.get("tags") if isinstance(y.get("tags"), list) else []
                    when_to_use = y.get("when_to_use", when_to_use)
                except Exception:
                    pass
        if not tags:
            tag_presets = {
                "01": ["深色", "产品站", "玻璃", "渐变"],
                "02": ["浅色", "拟物", "纸感", "单主角"],
                "03": ["深色", "无彩色", "创作台", "单入口"],
            }
            tags = tag_presets.get(num, ["内置"])
        out.append({
            "num": num,
            "meta": {"name": name, "kind": kind, "tags": tags, "when_to_use": when_to_use, "source": source_clean},
            "file": str(md_path) if md_path.is_file() else str(base / md_rel),
            "template": html_rel,
            "warnings": [],
            "incomplete": False,
        })
    return out


def find_user_recipe_files(base: Path, refs_dir: Path) -> list[Path]:
    user_dir = base / "user"
    if user_dir.is_dir():
        return sorted(
            p for p in user_dir.glob("*.md")
            if p.name != "README.md" and not p.name.startswith("_")
        )
    # 市场包扁平布局：references/user-<slug>.md
    return sorted(
        p for p in refs_dir.glob("user-*.md")
        if p.name not in ("user-recipes.md", "user-recipe-template.md") and not p.name.startswith("user-_")
    )


def build_recipes_table(args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    if args.file:
        report = lint_recipe_file(Path(args.file).resolve())
        return "", {"count": 1, "incomplete_count": 0 if report["ok"] else 1, "items": [report]}

    if args.recipes_dir:
        base = Path(args.recipes_dir).expanduser().resolve()
        refs_dir = base.parent if base.name == "design-recipes" else base
    else:
        base = SKILL_DIR / "references" / "design-recipes"
        refs_dir = SKILL_DIR / "references"
        if not base.is_dir():
            # 市场包扁平布局
            refs_dir = SKILL_DIR / "references"
            base = refs_dir

    builtins = load_builtin_recipes(base, refs_dir)
    user_files = find_user_recipe_files(base, refs_dir)
    users = []
    for p in user_files:
        r = lint_recipe_file(p)
        r["_path_obj"] = p
        users.append(r)

    # 稳定排序：按 slug，再按文件名
    users.sort(key=lambda r: (str(r["meta"].get("slug") or ""), Path(r["file"]).name))

    lines = [
        "| # | 配方 | 来源 | 标签 | 适用场景 | 选它？ |",
        "|---|---|---|---|---|---|",
    ]
    warnings_map: list[str] = []
    for b in builtins:
        m = b["meta"]
        tag_txt = "/".join(str(t) for t in m["tags"][:5])
        kind_badge = f"[{m['kind']}] " if m.get("kind") != "site" else ""
        lines.append(f"| {b['num']} | {m['name']} | 内置 | {tag_txt} | {m['when_to_use']} | ☐ |")

    if not users:
        lines.append("| — | （暂无用户自定义配方，放进用户配方目录即自动出现（市场扁平包为 `references/user-<slug>.md`）；视频学习产出先经视觉复核与入库确认后落在这里） | — | — | — | — |")
    for idx, u in enumerate(users, start=1):
        m = u["meta"]
        tag_txt = "/".join(str(t) for t in m["tags"][:5])
        kind_badge = f"[{m['kind']}] " if m.get("kind") != "site" else ""
        label = f"{kind_badge}{m['name']}" + (" ⚠️" if u["incomplete"] else "")
        src_short = re.sub(r"^https?://", "", str(m.get("source") or "用户自定义"))[:32]
        src_label = f"用户自定义 · {src_short}" if m.get("source") else "用户自定义"
        lines.append(f"| U{idx} | {label} | {src_label} | {tag_txt} | {m['when_to_use']} | ☐ |")
        if u["warnings"]:
            warnings_map.append(f"- U{idx} `{m['name']}`：" + "；".join(u["warnings"]))

    lines.append("| — | 不用配方（走 N 组 / 自由方向） | — | — | — | ☐ |")
    table_md = "\n".join(lines)
    if warnings_map:
        table_md += "\n\n**配方完整性提示（⚠️ 仍可被选，但实现时需留意缺口）：**\n" + "\n".join(warnings_map)

    stats = {
        "builtin_count": len(builtins),
        "user_count": len(users),
        "incomplete_count": sum(1 for u in users if u["incomplete"]),
        "users": [
            {
                "code": f"U{i+1}", "name": u["meta"]["name"], "slug": u["meta"]["slug"],
                "kind": u["meta"]["kind"], "file": u["file"], "incomplete": u["incomplete"],
                "warnings": u["warnings"],
            }
            for i, u in enumerate(users)
        ],
    }
    if args.update_index and (base / "README.md").is_file():
        sync_user_index_md(base / "README.md", users)
    return table_md, stats


def sync_user_index_md(readme_path: Path, users: list[dict[str, Any]]) -> None:
    if not readme_path.is_file():
        return
    text = readme_path.read_text(encoding="utf-8")
    header = "### 用户自定义配方索引"
    idx = text.find(header)
    if idx < 0:
        return
    next_heading = re.search(r"\n#{2,3}\s+", text[idx + len(header):])
    tail = text[idx + len(header):][next_heading.start():] if next_heading else "\n"
    table = [
        "| # | 配方 | 类型 | 来源 | 标签 | 文件 | 备注 |",
        "|---|---|---|---|---|---|---|",
    ]
    if not users:
        table.append("| — | （暂无） | — | — | — | — | 把 `<slug>.md` 放进 `./user/` 即自动出现在选择门 |")
    else:
        for i, u in enumerate(users, start=1):
            m = u["meta"]
            tags = "/".join(str(t) for t in m["tags"][:4])
            fname = Path(u["file"]).name
            note = "⚠️ 不完整：" + "；".join(u["warnings"][:1]) if u["incomplete"] else "已校验"
            table.append(f"| U{i} | {m['name']} | {m['kind']} | {m.get('source') or '原创'} | {tags} | [`{fname}`](./user/{fname}) | {note} |")
    new_text = text[:idx].rstrip("\n") + "\n\n" + header + "\n\n" + "\n".join(table) + "\n" + tail.rstrip("\n") + "\n"
    readme_path.write_text(new_text, encoding="utf-8")


def cmd_recipes(args: argparse.Namespace) -> int:
    table_md, stats = build_recipes_table(args)
    if args.file:
        print(json.dumps(stats["items"][0], ensure_ascii=False, indent=2))
        return 0 if stats["items"][0]["ok"] else 1
    out_obj = {"markdown_table": table_md, "stats": stats}
    if args.json:
        print(json.dumps(out_obj, ensure_ascii=False, indent=2))
    else:
        print(table_md)
        print(f"\n<!-- built-in={stats['builtin_count']}, user={stats['user_count']}, incomplete_user={stats['incomplete_count']} -->")
    return 0


def cmd_lint_recipe(args: argparse.Namespace) -> int:
    report = lint_recipe_file(Path(args.file).resolve())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="frontend-hub router preflight & recipe gate checker")
    sub = p.add_subparsers(dest="command", required=True)

    ps = sub.add_parser("scan-skills", help="按 frontmatter name 扫描已装技能与 MCP 配置")
    ps.add_argument("--root", action="append", default=[], help="额外技能根目录")
    ps.add_argument("--assume-available", action="append", default=[], help="会话技能目录中存在但不在磁盘的技能名（如内置技能）")
    ps.add_argument("--mcp-config", help="mcp.json 路径（默认 ~/.workbuddy/mcp.json）")
    ps.set_defaults(func=cmd_scan_skills)

    pr = sub.add_parser("route-check", help="校验能力清单与依赖预检（stdin 或 --json-file 传 JSON）")
    pr.add_argument("--json-file", help="路由 JSON 文件路径；不给则从 stdin 读")
    pr.add_argument("--out", help="把检查结果写入 JSON 文件")
    pr.add_argument("--root", action="append", default=[], help="额外技能根目录")
    pr.add_argument("--assume-available", action="append", default=[], help="额外视为已安装的技能名")
    pr.add_argument("--mcp-config", help="mcp.json 路径")
    pr.set_defaults(func=cmd_route_check)

    pc = sub.add_parser("recipes", help="输出 0.1.1 配方选择表并校验用户配方完整性")
    pc.add_argument("--recipes-dir", help="design-recipes 目录路径（默认相对本脚本定位）")
    pc.add_argument("--json", action="store_true", help="输出 JSON（含表格 Markdown 与统计）")
    pc.add_argument("--update-index", action="store_true", help="同步刷新配方索引 README.md 的用户自定义配方索引表")
    pc.add_argument("--file", help="只校验指定单个配方 md 文件")
    pc.set_defaults(func=cmd_recipes)

    pl = sub.add_parser("lint-recipe", help="校验单个配方 md（YAML 头 + 十节 + 模板存在性）")
    pl.add_argument("--file", required=True, help="配方 md 文件路径")
    pl.set_defaults(func=cmd_lint_recipe)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
