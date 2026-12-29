#!/usr/bin/env python3
"""frontend-hub · 短视频 / 抖音链接 → 可验证设计动效证据包。

子命令：
  parse      从分享文案 / 链接文件解析并去重链接（不联网）
  run        批量下载（或读本地视频）→ 抽帧拼图 + 场景切分 + 动效曲线拟合 + 取色 + 音轨导出
  summarize  合并各条目 meta.json / evidence.json / transcript.txt，重生成 batch-summary.md
  scaffold   为已分析的条目生成十节齐全的视频配方草稿（写到 staging，不直接污染用户配方库）

定位与输出纪律：
  - 资源路径一律相对 __file__ 解析；缓存默认落在 <cwd>/.build/frontend-hub-video/，
    可用 --out-dir 或环境变量 FRONTEND_HUB_VIDEO_CACHE 覆盖。脚本内不硬编码盘符。
  - 不自动读取浏览器 Cookie（涉及隐私）；需要登录态时由用户显式传 --cookies 或 --cookies-from-browser。
  - 下载失败的链接逐条记录原因与补救路径，绝不伪造「已观看」结论。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

SKILL_DIR = Path(os.path.dirname(os.path.abspath(__file__))).resolve().parent
DEFAULT_CACHE_ROOT = Path.cwd() / ".build" / "frontend-hub-video"
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
URL_RE = re.compile(r"https?://[^\s<>\"'）】\]\u3009]+", re.IGNORECASE)
TRAILING_PUNCT = ",，。.!！?？;；:：、)]}）】"

BEZIER_PRESETS = [
    {"name": "linear", "bezier": (0.0, 0.0, 1.0, 1.0), "gsap": "none", "motion": "linear"},
    {"name": "power1.out", "bezier": (0.0, 0.0, 0.58, 1.0), "gsap": "power1.out", "motion": [0, 0, 0.58, 1]},
    {"name": "power2.out", "bezier": (0.25, 0.46, 0.45, 0.94), "gsap": "power2.out", "motion": [0.25, 0.46, 0.45, 0.94]},
    {"name": "power3.out", "bezier": (0.215, 0.61, 0.355, 1.0), "gsap": "power3.out", "motion": [0.215, 0.61, 0.355, 1]},
    {"name": "expo.out", "bezier": (0.16, 1.0, 0.3, 1.0), "gsap": "expo.out", "motion": [0.16, 1, 0.3, 1]},
    {"name": "power1.inOut", "bezier": (0.45, 0.0, 0.55, 1.0), "gsap": "power1.inOut", "motion": [0.45, 0, 0.55, 1]},
    {"name": "power2.inOut", "bezier": (0.65, 0.0, 0.35, 1.0), "gsap": "power2.inOut", "motion": [0.65, 0, 0.35, 1]},
    {"name": "power2.in", "bezier": (0.55, 0.055, 0.675, 0.19), "gsap": "power2.in", "motion": [0.55, 0.055, 0.675, 0.19]},
]


def default_cache_root() -> Path:
    env = os.environ.get("FRONTEND_HUB_VIDEO_CACHE")
    return Path(env).resolve() if env else DEFAULT_CACHE_ROOT.resolve()


def find_ffmpeg() -> str | None:
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def extract_urls(text: str) -> list[str]:
    out: list[str] = []
    for m in URL_RE.finditer(text):
        u = m.group(0).rstrip(TRAILING_PUNCT)
        if u not in out:
            out.append(u)
    return out


def classify_url(url: str) -> dict[str, Any]:
    low = url.lower()
    if "douyin.com" in low or "iesdouyin.com" in low:
        platform = "douyin"
    elif "xiaohongshu.com" in low or "xhslink.com" in low:
        platform = "xiaohongshu"
    elif "bilibili.com" in low or "b23.tv" in low:
        platform = "bilibili"
    else:
        platform = "generic"
    m = re.search(r"/(?:video|note)/(\d+)", url)
    external_id = m.group(1) if m else ""
    return {
        "platform": platform,
        "url": url,
        "external_id": external_id,
        "key": external_id or hashlib.sha1(url.encode("utf-8")).hexdigest()[:12],
    }


def resolve_redirect(url: str, timeout: int = 12) -> str:
    """只解析短链重定向得到规范 URL（含 aweme id），失败时原样返回。"""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                )
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.geturl() or url
    except Exception:
        return url


def collect_input_specs(inputs: list[str], links_files: list[str]) -> list[dict[str, Any]]:
    raw_urls: list[str] = []
    local_paths: list[Path] = []

    def add_local_candidate(raw_path: str) -> None:
        p = Path(raw_path.strip().strip('"').strip("'")).expanduser()
        try:
            if not p.exists():
                return
        except OSError:
            return
        if p.is_dir():
            for f in sorted(p.iterdir()):
                if f.is_file() and f.suffix.lower() in VIDEO_EXTS and f.resolve() not in local_paths:
                    local_paths.append(f.resolve())
        elif p.suffix.lower() in VIDEO_EXTS and p.resolve() not in local_paths:
            local_paths.append(p.resolve())

    def add_token(tok: str) -> None:
        tok = tok.strip()
        if not tok:
            return
        for u in extract_urls(tok):
            if u not in raw_urls:
                raw_urls.append(u)
        # 本地路径既可能是整行输入，也可能混在「短链 + 文字 + 本地 mp4 路径」同一行里
        add_local_candidate(tok)
        for m in re.findall(r"[A-Za-z]:\\[^\s<>\"'|]+|/(?:Users|home|tmp|mnt|var)/[^\s<>\"']+", tok):
            add_local_candidate(m.rstrip(TRAILING_PUNCT))

    for item in inputs:
        add_token(item)
    for lf in links_files:
        text = Path(lf).read_text(encoding="utf-8")
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                add_token(line)

    specs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in local_paths:
        key = f"local:{p}"
        if key in seen:
            continue
        seen.add(key)
        specs.append({"kind": "local", "path": str(p), "key": p.stem[:40]})
    for u in raw_urls:
        c = classify_url(u)
        if c["key"] in seen:
            continue
        seen.add(c["key"])
        specs.append({"kind": "url", **c})
    return specs


def cmd_parse(args: argparse.Namespace) -> int:
    specs = collect_input_specs(args.inputs, args.links_file)
    data = {"count": len(specs), "items": specs}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if specs else 2


def match_local_drop(local_dir: Path | None, url: str, resolved_url: str, key: str) -> Path | None:
    if not local_dir or not local_dir.is_dir():
        return None
    files = [p for p in sorted(local_dir.iterdir()) if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
    ids = set(re.findall(r"\d{12,}", url + " " + resolved_url))
    if key.isdigit():
        ids.add(key)
    for f in files:
        stem = f.stem
        if key and key in stem:
            return f.resolve()
        if ids and any(i in stem for i in ids):
            return f.resolve()
    return None


_YTDLP_PY_CACHE: list[str] | None = None


def find_ytdlp_python() -> list[str] | None:
    """找到装了 yt_dlp 的解释器。

    WorkBuddy Bash 的 `python` 常指向 ~/.workbuddy/binaries/python（不含 yt_dlp/cv2），
    而系统 Python 通过 `py -3` 调用。这里依次探测并缓存可用前缀。
    """
    global _YTDLP_PY_CACHE
    if _YTDLP_PY_CACHE is not None:
        return _YTDLP_PY_CACHE or None
    import importlib.util
    import shutil

    candidates: list[list[str]] = []
    if importlib.util.find_spec("yt_dlp") is not None:
        candidates.append([sys.executable])
    py_launcher = shutil.which("py")
    if py_launcher:
        candidates.append([py_launcher, "-3"])
    for name in ("python3", "python"):
        p = shutil.which(name)
        if p and Path(p).resolve() != Path(sys.executable).resolve():
            candidates.append([p])
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        for p in sorted(Path(local_app).glob("Programs/Python/Python*/python.exe"), reverse=True):
            candidates.append([str(p)])

    for prefix in candidates:
        try:
            r = subprocess.run(
                prefix + ["-c", "import yt_dlp"],
                capture_output=True, timeout=15, check=False,
            )
            if r.returncode == 0:
                _YTDLP_PY_CACHE = prefix
                return prefix
        except Exception:
            continue
    _YTDLP_PY_CACHE = []
    return None


def download_with_ytdlp(url: str, item_dir: Path, args: argparse.Namespace) -> dict[str, Any]:
    dl_dir = item_dir / "download"
    dl_dir.mkdir(parents=True, exist_ok=True)
    py_cmd = find_ytdlp_python()
    if py_cmd is None:
        return {
            "ok": False,
            "method": "yt-dlp",
            "error": "未找到安装了 yt_dlp 的 Python 解释器（当前解释器与 py -3 均未安装 yt-dlp）。请运行 `py -3 -m pip install yt-dlp` 后重试。",
            "recovery_hint": "安装 yt-dlp 后重跑，或直接把下载好的 mp4 文件路径传给本脚本（local 输入不需要 yt-dlp）。",
            "log": "",
            "elapsed_sec": 0,
        }
    ffmpeg = find_ffmpeg()
    cmd = [
        *py_cmd, "-m", "yt_dlp",
        "--no-playlist", "--newline",
        "--write-info-json",
        "--format", args.format,
        "--socket-timeout", "20",
        "--retries", "2",
        "--output", str(dl_dir / "%(id)s.%(ext)s"),
        "--add-header", "Referer: https://www.douyin.com/",
        "--add-header",
        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    ]
    if ffmpeg:
        cmd += ["--ffmpeg-location", str(Path(ffmpeg).parent)]
    if args.cookies:
        cmd += ["--cookies", str(Path(args.cookies).expanduser())]
    if args.cookies_from_browser:
        cmd += ["--cookies-from-browser", args.cookies_from_browser]
    if args.extra_ytdlp:
        cmd += args.extra_ytdlp
    cmd.append(url)

    log_path = item_dir / "download.log"
    t0 = time.time()
    try:
        with log_path.open("w", encoding="utf-8", errors="replace") as logf:
            proc = subprocess.run(
                cmd, stdout=logf, stderr=subprocess.STDOUT,
                timeout=args.download_timeout, check=False,
            )
        code = proc.returncode
        timed_out = False
    except subprocess.TimeoutExpired:
        code = -1
        timed_out = True
        with log_path.open("a", encoding="utf-8") as logf:
            logf.write(f"\n[TIMEOUT after {args.download_timeout}s]\n")

    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    videos = [
        p for p in dl_dir.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS and not p.name.endswith(".part")
    ]
    videos.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    info_files = sorted(dl_dir.glob("*.info.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    info: dict[str, Any] = {}
    if info_files:
        try:
            info = json.loads(info_files[0].read_text(encoding="utf-8"))
        except Exception:
            info = {}
    if code == 0 and videos:
        return {
            "ok": True,
            "video_path": videos[0].resolve(),
            "info": info,
            "method": "yt-dlp",
            "elapsed_sec": round(time.time() - t0, 2),
            "log": str(log_path),
        }
    if "Fresh cookies" in log_text:
        hint = (
            "抖音返回 `Fresh cookies are needed`（要新鲜浏览器 Cookie，不一定需要登录，只要对应浏览器近期打开过 douyin.com）："
            "① 首选经 cuddles 同意后加 `--cookies-from-browser chrome`（或 edge）重跑；"
            "② 或提供导出的 Netscape `cookies.txt`（`--cookies` 路径）；"
            "③ 或他在浏览器手动下载 mp4 到文件夹（`--local-dir` 自动按 ID 配对）/ 直接发 mp4 进会话。"
        )
    else:
        hint = (
            "抖音网页端常要求登录 Cookie 或触发滑块验证。补救顺序："
            "① 用户显式提供 --cookies cookies.txt（浏览器导出 Netscape 格式）或显式授权 --cookies-from-browser chrome/edge；"
            "② 用户在浏览器手动下载 mp4 到 --local-dir 目录（文件名含视频 ID）后重跑；"
            "③ 用户直接把 mp4 文件路径或文件发进会话，作为 local 输入重跑。"
        )
    return {
        "ok": False,
        "method": "yt-dlp",
        "error": ("timeout" if timed_out else f"exit={code}") + ": " + log_text[-1500:],
        "recovery_hint": hint,
        "log": str(log_path),
        "elapsed_sec": round(time.time() - t0, 2),
    }


def bezier_y_for_x(x1: float, y1: float, x2: float, y2: float, x_val: float) -> float:
    """三次贝塞尔给定 x 求 y（二分求参数 s，x0=0, x3=1）。"""
    lo, hi = 0.0, 1.0
    for _ in range(36):
        s = (lo + hi) / 2.0
        inv = 1.0 - s
        x = 3 * inv * inv * s * x1 + 3 * inv * s * s * x2 + s * s * s
        if x < x_val:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2.0
    inv = 1.0 - s
    return 3 * inv * inv * s * y1 + 3 * inv * s * s * y2 + s * s * s


def analyze_motion(flow_frames: list[tuple]) -> list[dict[str, Any]]:
    """从 (t, vx, vy, energy_rate) 光流序列估计运动段落与缓动形态。

    - vx, vy：活跃像素（帧内光流幅值前 15%）的平均位移速度（屏幕宽/高比例每秒），避免静止背景淹没运动 UI。
    - energy_rate：全帧平均光流幅值速率，用于检出缩放/形变等净平移接近 0 的局部动效。

    注意：这是屏幕二维投影轨迹拟合，属于推断证据（⚠️），不是源码参数。
    """
    import numpy as np
    if len(flow_frames) < 8:
        return []
    arr = np.asarray(flow_frames, dtype=np.float64)
    t = arr[:, 0]
    vx = arr[:, 1]
    vy = arr[:, 2]
    energy = arr[:, 3] if arr.shape[1] >= 4 else np.hypot(vx, vy)
    dt = float(np.median(np.diff(t)))
    if dt <= 0:
        return []
    fps_eff = 1.0 / dt
    speed = energy * fps_eff
    if len(speed) >= 5:
        kernel = np.array([0.25, 0.5, 0.25])
        speed_s = np.convolve(speed, kernel, mode="same")
    else:
        speed_s = speed
    p90 = float(np.percentile(speed_s, 90))
    median_s = float(np.median(speed_s))
    # 阈值相对自适应：比中位底噪高 3 倍，且不低于 90 分位峰值的 30%
    thresh = max(median_s * 3.0, p90 * 0.30, 1e-5)
    if p90 < max(1e-4, median_s * 1.8):
        return []

    active = speed_s >= thresh
    intervals: list[tuple[int, int]] = []
    i = 0
    while i < len(active):
        if active[i]:
            j = i
            while j + 1 < len(active) and active[j + 1]:
                j += 1
            intervals.append((i, j))
            i = j + 1
        else:
            i += 1
    # 合并间隔 < 0.08s 的相邻段
    merged: list[list[int]] = []
    for a, b in intervals:
        if merged and (t[a] - t[merged[-1][1]]) <= 0.08:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    # 过滤太短的抖动
    merged = [m for m in merged if t[m[1]] - t[m[0]] >= 0.10]

    bursts: list[dict[str, Any]] = []
    grid = np.linspace(0.0, 1.0, 50)
    for a, b in merged[:24]:
        sl = slice(a, b + 1)
        ts = t[sl]
        dur = float(ts[-1] - ts[0] + dt)
        cx = np.cumsum(vx[sl]) * dt
        cy = np.cumsum(vy[sl]) * dt
        net_x, net_y = float(cx[-1]), float(cy[-1])
        net_len = math.hypot(net_x, net_y)
        path_len = float(np.sum(np.hypot(np.diff(cx, prepend=0), np.diff(cy, prepend=0))))
        directionality = min(1.0, net_len / path_len) if path_len > 1e-6 else 0.0
        # 局部缩放/形变：净平移很小，用能量曲线的积分做进度包络拟合
        local_morph = net_len < 0.012 or directionality < 0.25
        if not local_morph:
            ux, uy = net_x / net_len, net_y / net_len
            proj = cx * ux + cy * uy
            progress = proj / (float(proj[-1]) or net_len)
            max_p, min_p = float(np.max(progress)), float(np.min(progress))
        else:
            ux, uy = 0.0, 0.0
            progress = np.concatenate([[0.0], np.cumsum(speed_s[sl][1:]) * dt])
            if progress[-1] > 0:
                progress = progress / progress[-1]
            max_p, min_p = float(np.max(progress)), float(np.min(progress))
        overshoot = (not local_morph) and (max_p > 1.08 or min_p < -0.08)
        local_speed = speed_s[sl]
        peak_pos = float(ts[int(np.argmax(local_speed))] - ts[0]) / max(float(ts[-1] - ts[0]), 1e-3)

        mono = np.maximum.accumulate(np.clip(progress, 0.0, 1.0))
        if mono[-1] > 0:
            mono = mono / mono[-1]
        obs = np.interp(grid, np.linspace(0, 1, len(mono)), mono)
        best = None
        best_rmse = 1e9
        for preset in BEZIER_PRESETS:
            x1, y1, x2, y2 = preset["bezier"]
            pred = np.array([bezier_y_for_x(x1, y1, x2, y2, float(g)) for g in grid])
            rmse = float(np.sqrt(np.mean((obs - pred) ** 2)))
            if rmse < best_rmse:
                best_rmse = rmse
                best = preset
        assert best is not None
        quiet_after = 0.0
        if b + 1 < len(t):
            k = b + 1
            while k < len(t) and speed_s[k] < thresh * 0.6 and t[k] - t[b + 1] < 5.0:
                k += 1
            quiet_after = float(t[k - 1] - t[b])

        if local_morph:
            direction = "local-scale/morph（局部缩放或形变，净平移占比低）"
        else:
            axis = "horizontal" if abs(ux) >= abs(uy) * 2 else ("vertical" if abs(uy) >= abs(ux) * 2 else "diagonal")
            if axis == "horizontal":
                sign = "→ (+x)" if ux > 0 else "← (-x)"
            elif axis == "vertical":
                sign = "↓ (+y)" if uy > 0 else "↑ (-y)"
            else:
                sign = ("右" if ux > 0 else "左") + ("下" if uy > 0 else "上")
            direction = f"{axis} {sign}"

        easing_label = (
            "spring / back.out（存在过冲）" if overshoot else best["name"]
        )
        confidence = "medium" if dur < 2.5 and (directionality > 0.35 or local_morph) else "low"
        bursts.append({
            "start_sec": round(float(ts[0]), 3),
            "end_sec": round(float(ts[-1]), 3),
            "duration_ms_est": int(round(dur * 1000)),
            "quiet_after_ms_est": int(round(max(0.0, quiet_after - dt) * 1000)),
            "direction": direction,
            "directionality_0_to_1": round(directionality, 2),
            "peak_speed_position_0_to_1": round(peak_pos, 2),
            "overshoot_detected": overshoot,
            "progress_range": [round(min_p, 3), round(max_p, 3)],
            "easing_estimate": easing_label,
            "cubic_bezier_if_no_overshoot": list(best["bezier"]) if not overshoot else None,
            "gsap_ease_candidate": None if overshoot else best["gsap"],
            "motion_ease_candidate": None if overshoot else best["motion"],
            "fit_rmse": round(best_rmse, 4),
            "fit_note": "局部形变拟合自能量包络（非位移曲线）" if local_morph else "拟合自活跃像素主方向位移曲线",
            "confidence": confidence,
            "evidence_level": "⚠️ 推断（视频二维像素光流拟合，非源码参数）",
        })
    return bursts


def extract_palette_and_keyframes(
    jpegs: list[bytes], timestamps: list[float], cut_flags: list[bool],
    max_gap: float, max_frames: int, out_dir: Path, fps: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str], dict[str, Any]]:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    n = len(jpegs)
    if n == 0:
        raise RuntimeError("no frames decoded from video")
    cuts = {i for i, flag in enumerate(cut_flags) if flag}
    chosen: set[int] = {0, n - 1}
    # 场景切点全保留（超限时均匀抽稀切点）
    cut_list = sorted(cuts)
    budget_cuts = max(2, int(max_frames * 0.65))
    if len(cut_list) > budget_cuts:
        idxs = np.linspace(0, len(cut_list) - 1, budget_cuts).round().astype(int)
        cut_list = [cut_list[k] for k in sorted(set(idxs))]
    chosen.update(cut_list)

    def fill_gaps() -> None:
        while True:
            cur = sorted(chosen)
            worst_gap = 0.0
            worst_pos = None
            for a, b in zip(cur[:-1], cur[1:]):
                gap = timestamps[b] - timestamps[a]
                if gap > worst_gap:
                    worst_gap, worst_pos = gap, (a, b)
            if worst_pos is None or worst_gap <= max_gap or len(chosen) >= max_frames:
                break
            a, b = worst_pos
            # 在 (a, b) 内找时间上最接近中点的未选样本
            mid_t = (timestamps[a] + timestamps[b]) / 2.0
            cand = min(range(a + 1, b), key=lambda k: abs(timestamps[k] - mid_t)) if b - a > 1 else None
            if cand is None or cand in chosen:
                break
            chosen.add(cand)

    fill_gaps()
    sel = sorted(chosen)
    if n - 1 not in sel:
        sel[-1] = n - 1
    sel = sorted(set(sel))[:max_frames]
    if (n - 1) not in sel:
        sel[-1] = n - 1

    frames_dir = out_dir / "frames"
    sheets_dir = out_dir / "sheets"
    frames_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir.mkdir(parents=True, exist_ok=True)

    keyframes: list[dict[str, Any]] = []
    images: list[Any] = []
    for order, idx in enumerate(sel, start=1):
        t_sec = timestamps[idx]
        img = Image.open(io.BytesIO(jpegs[idx])).convert("RGB")
        images.append(img)
        fname = f"frame_{order:03d}_t{t_sec:07.2f}s.jpg"
        img.save(frames_dir / fname, quality=90)
        keyframes.append({
            "order": order,
            "timestamp_sec": round(t_sec, 3),
            "is_scene_cut": idx in cuts,
            "file": f"frames/{fname}",
        })

    font = None
    for cand in [Path(os.environ.get("WINDIR", "")) / "Fonts" / "arial.ttf" if os.environ.get("WINDIR") else None]:
        if cand and cand.is_file():
            try:
                font = ImageFont.truetype(str(cand), 16)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()

    cols, rows = 4, 4
    per_sheet = cols * rows
    cell_w, label_h = 360, 26
    first_img = images[0]
    cell_h = max(120, int(round(cell_w * first_img.height / first_img.width)))
    sheet_rel_paths: list[str] = []
    for s_idx in range(0, len(images), per_sheet):
        chunk = images[s_idx:s_idx + per_sheet]
        kf_chunk = keyframes[s_idx:s_idx + per_sheet]
        canvas = Image.new("RGB", (cols * cell_w, rows * (cell_h + label_h)), (18, 18, 18))
        draw = ImageDraw.Draw(canvas)
        for pos, (im, kf) in enumerate(zip(chunk, kf_chunk)):
            r, c = divmod(pos, cols)
            x, y = c * cell_w, r * (cell_h + label_h)
            thumb = im.copy()
            thumb.thumbnail((cell_w, cell_h))
            ox = x + (cell_w - thumb.width) // 2
            oy = y + label_h + (cell_h - thumb.height) // 2
            canvas.paste(thumb, (ox, oy))
            tag = "CUT" if kf["is_scene_cut"] else "   "
            label = f"#{kf['order']:03d} t={kf['timestamp_sec']:6.2f}s {tag}"
            draw.rectangle([x, y, x + cell_w, y + label_h], fill=(0, 0, 0))
            draw.text((x + 8, y + 4), label, fill=(255, 230, 0) if kf["is_scene_cut"] else (235, 235, 235), font=font)
        sname = f"sheet_{s_idx // per_sheet + 1:02d}.jpg"
        canvas.save(sheets_dir / sname, quality=88)
        sheet_rel_paths.append(f"sheets/{sname}")

    # 取色：8 张均匀抽样关键帧拼小图做 median-cut 量化
    pick = np.linspace(0, len(sel) - 1, min(8, len(sel))).round().astype(int)
    tiles = []
    for p in sorted(set(pick)):
        arr = np.asarray(Image.open(io.BytesIO(jpegs[sel[int(p)]])).convert("RGB").resize((96, 96), Image.Resampling.BILINEAR))
        tiles.append(arr)
    big = np.concatenate(tiles, axis=1)
    q = Image.fromarray(big).quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette() or []
    counts = sorted(q.getcolors() or [], reverse=True)
    total_px = sum(cnt for cnt, _ in counts) or 1
    palette: list[dict[str, Any]] = []
    for cnt, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        palette.append({
            "hex": f"#{r:02X}{g:02X}{b:02X}",
            "rgb": [r, g, b],
            "share_pct": round(cnt * 100.0 / total_px, 2),
        })
    # 边框中位色估计背景色
    first_arr = np.asarray(images[0])
    h, w, _ = first_arr.shape
    border = np.concatenate([
        first_arr[: max(2, h // 25), :, :].reshape(-1, 3),
        first_arr[-max(2, h // 25):, :, :].reshape(-1, 3),
        first_arr[:, : max(2, w // 25), :].reshape(-1, 3),
        first_arr[:, -max(2, w // 25):, :].reshape(-1, 3),
    ], axis=0)
    bg_med = np.median(border, axis=0).astype(int)
    bg_hex = f"#{int(bg_med[0]):02X}{int(bg_med[1]):02X}{int(bg_med[2]):02X}"

    meta_info = {
        "keyframe_count": len(keyframes),
        "scene_cut_count": len(cuts),
        "contact_sheets": sheet_rel_paths,
        "contact_sheet_cell_capacity": len(sheet_rel_paths) * per_sheet,
    }
    return palette, keyframes, sheet_rel_paths, {**meta_info, "estimated_background_hex": bg_hex}


def relative_luminance(rgb: list[int]) -> float:
    vals = []
    for c in rgb:
        v = c / 255.0
        vals.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast_ratio(rgb1: list[int], rgb2: list[int]) -> float:
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def analyze_video_file(video_path: Path, item_dir: Path, args: argparse.Namespace) -> dict[str, Any]:
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"OpenCV cannot open video: {video_path}")
    fps_raw = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    fps = fps_raw if 1.0 <= fps_raw <= 240.0 else 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration_est = total_frames / fps if total_frames > 0 else 0.0

    sample_fps = min(fps, max(1.0, float(args.sample_fps)))
    stride = max(1, int(round(fps / sample_fps)))
    # 控制抽帧样本总数 <= 900，防止超长视频占内存
    est_samples = (total_frames / stride) if total_frames > 0 else 600
    if est_samples > 900:
        stride = int(math.ceil((total_frames or int(duration_est * fps)) / 900.0))

    flow_max_dim = 256
    flow_step = max(1, int(round(fps / 30.0)))
    flow_prev_gray = None
    flow_prev_t = None

    jpegs: list[bytes] = []
    timestamps: list[float] = []
    small_grays: list[Any] = []
    flow_frames: list[tuple[float, float, float]] = []

    idx = 0
    max_read_sec = float(args.max_analyze_seconds)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = idx / fps
        if t > max_read_sec:
            break
        if idx % stride == 0:
            h, w = frame.shape[:2]
            scale = min(1.0, float(args.frame_width) / max(1, w))
            out_img = cv2.resize(frame, (int(round(w * scale)), int(round(h * scale))), interpolation=cv2.INTER_AREA) if scale < 1.0 else frame
            ok_enc, buf = cv2.imencode(".jpg", out_img, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
            if ok_enc:
                jpegs.append(buf.tobytes())
                timestamps.append(t)
                small_grays.append(cv2.cvtColor(cv2.resize(frame, (64, 36)), cv2.COLOR_BGR2GRAY))

        if idx % flow_step == 0 and t <= float(args.motion_max_seconds):
            fh = max(16, int(round(height * flow_max_dim / max(1, width)))) if height and width else 144
            gray_flow = cv2.cvtColor(cv2.resize(frame, (flow_max_dim, fh)), cv2.COLOR_BGR2GRAY)
            if flow_prev_gray is not None and flow_prev_t is not None and t - flow_prev_t > 1e-4:
                flow = cv2.calcOpticalFlowFarneback(flow_prev_gray, gray_flow, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                mag = np.hypot(flow[..., 0], flow[..., 1])
                dt_flow = t - flow_prev_t
                # 取帧内光流幅值前 15% 的活跃像素求平均位移速度，避免大面积静止背景把中位数拉成 0
                cutoff = float(np.percentile(mag, 85))
                mask = mag >= max(cutoff, 0.05)
                if np.any(mask):
                    dx_px = float(np.mean(flow[..., 0][mask]))
                    dy_px = float(np.mean(flow[..., 1][mask]))
                else:
                    dx_px = float(np.mean(flow[..., 0]))
                    dy_px = float(np.mean(flow[..., 1]))
                vx = (dx_px / flow_max_dim) / dt_flow
                vy = (dy_px / max(1, fh)) / dt_flow
                energy_rate = float(np.mean(mag)) / flow_max_dim / dt_flow
                flow_frames.append((t, vx, vy, energy_rate))
            flow_prev_gray = gray_flow
            flow_prev_t = t
        idx += 1
    # 若最后一帧没落在抽样步长上且未超分析上限，补采最后一帧，保证尾帧时间点不丢
    if timestamps and idx > 0 and (idx - 1) % stride != 0 and (idx - 1) / fps <= max_read_sec:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx - 1)
        ok_last, last_frame = cap.read()
        if ok_last:
            t_last = (idx - 1) / fps
            scale = min(1.0, float(args.frame_width) / max(1, width))
            out_last = cv2.resize(last_frame, (int(round(width * scale)), int(round(height * scale))), interpolation=cv2.INTER_AREA) if scale < 1.0 else last_frame
            ok_enc, buf = cv2.imencode(".jpg", out_last, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
            if ok_enc:
                jpegs.append(buf.tobytes())
                timestamps.append(t_last)
                small_grays.append(cv2.cvtColor(cv2.resize(last_frame, (64, 36)), cv2.COLOR_BGR2GRAY))
    cap.release()

    decoded_frames = max(1, idx)
    duration = (timestamps[-1] if timestamps else decoded_frames / fps)
    if total_frames > 0 and idx >= total_frames - 1 and total_frames / fps > 0:
        duration = total_frames / fps

    # 场景切点检测：相邻抽样帧灰度均差 + 局部阈值
    diffs = [0.0]
    for a, b in zip(small_grays[:-1], small_grays[1:]):
        diffs.append(float(np.mean(np.abs(a.astype(np.float32) - b.astype(np.float32)))))
    cuts: list[bool] = []
    for i, d in enumerate(diffs):
        if i == 0:
            cuts.append(False)
            continue
        neigh = diffs[max(0, i - 2): min(len(diffs), i + 3)]
        local_peak = d >= max(neigh) - 1e-6
        cuts.append(bool(d >= 16.0 and local_peak))

    palette, keyframes, sheet_paths, sheet_meta = extract_palette_and_keyframes(
        jpegs, timestamps, cuts, args.max_gap, args.max_frames, item_dir, fps
    )
    # 去掉首帧误判 CUT
    for kf in keyframes:
        if kf["order"] == 1:
            kf["is_scene_cut"] = False

    bursts = analyze_motion(flow_frames)
    bg_hex = sheet_meta["estimated_background_hex"]
    bg_rgb = [int(bg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    contrast_notes = []
    if len(palette) >= 2:
        ranked = sorted(palette, key=lambda c: contrast_ratio(c["rgb"], bg_rgb), reverse=True)
        best_fg = ranked[0]
        contrast_notes.append({
            "background_candidate": bg_hex,
            "foreground_candidate": best_fg["hex"],
            "wcag_contrast_ratio": contrast_ratio(best_fg["rgb"], bg_rgb),
        })

    evidence = {
        "evidence_legend": {
            "measured": "✅ 画面采样实测（来自视频帧像素统计；受压缩、字幕、贴纸遮挡影响）",
            "inferred": "⚠️ 推断（由二维像素光流拟合的时长/缓动候选，非源码参数；必须以拼图复核）",
        },
        "video": {
            "width": width, "height": height, "fps_reported": round(fps_raw, 3),
            "fps_used": round(fps, 3), "duration_sec": round(duration, 3),
            "aspect_ratio": f"{width}:{height}" if not width or not height else f"{width // math.gcd(width, height)}:{height // math.gcd(width, height)}",
            "analyzed_until_sec": round(timestamps[-1], 2) if timestamps else 0,
        },
        "palette_measured": palette,
        "background_border_estimate": bg_hex,
        "contrast_check": contrast_notes,
        "motion_bursts_inferred": bursts,
        "scene_cut_timestamps_sec": [round(t, 2) for t, c in zip(timestamps, cuts) if c and t > 0.2],
        **sheet_meta,
        "keyframes": keyframes,
        "caveats": [
            "视频像素色值受压缩、滤镜、字幕条、抖音水印与作者设备色差影响；用色相与明暗角色，不把单个 HEX 当品牌标准值。",
            "motion_bursts_inferred 由二维屏幕光流拟合：镜头推拉、3D 透视、剪辑变速、遮罩转场都会改变曲线形态；必须结合关键帧拼图人工/模型复核。",
            "口播/字幕明确说出的参数属于独立证据（写入 transcript.txt 后标 ✅ 口播参数），优先级高于像素拟合。",
        ],
    }
    (item_dir / "evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    audio_path = None
    if args.extract_audio:
        ffmpeg = find_ffmpeg()
        if ffmpeg:
            audio_dir = item_dir / "audio"
            audio_dir.mkdir(exist_ok=True)
            wav = audio_dir / "audio_16k_mono.wav"
            cmd = [ffmpeg, "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
            if proc.returncode == 0 and wav.is_file() and wav.stat().st_size > 1024:
                audio_path = wav.resolve()

    return {
        "evidence": evidence,
        "audio_wav": str(audio_path) if audio_path else None,
    }


def write_item_markdown(item_dir: Path, meta: dict[str, Any], evidence: dict[str, Any], transcript: str) -> None:
    v = evidence["video"]
    pal_lines = [f"| `{p['hex']}` | {p['share_pct']}% |" for p in evidence.get("palette_measured", [])]
    burst_lines = []
    for i, b in enumerate(evidence.get("motion_bursts_inferred", []), start=1):
        bezier = b["cubic_bezier_if_no_overshoot"]
        bz = ", ".join(f"{x:.3f}" for x in bezier) if bezier else "—（过冲，考虑 spring / back.out）"
        gsap = b.get("gsap_ease_candidate") or "—"
        burst_lines.append(
            f"| M{i} | {b['start_sec']:.2f}–{b['end_sec']:.2f}s | {b['duration_ms_est']} | {b['direction']} "
            f"| {b['peak_speed_position_0_to_1']} | {'是' if b['overshoot_detected'] else '否'} "
            f"| {b['easing_estimate']}（`{bz}`，GSAP `{gsap}`） | {b['confidence']} |"
        )
    cuts = evidence.get("scene_cut_timestamps_sec", [])
    cut_str = ", ".join(f"{t:.2f}s" for t in cuts[:80]) + (" …" if len(cuts) > 80 else "")
    sheets = "\n".join(f"- `{s}`" for s in evidence.get("contact_sheets", []))

    sheet_count = len(evidence.get("contact_sheets", []))
    md = f"""# 证据包 · {meta.get('title') or meta.get('item_id')}

> 本文件是**证据记录**，不是配方结论。结论必须等 Agent 用 ViewImage 看完下列关键帧拼图后写入「视觉复核区」。
> 标注：✅ 画面采样实测 / ✅ 口播参数（来自转录） / ⚠️ 推断（像素光流拟合或模型推测）。

## 1. 来源与元信息

- 原始链接 / 文件：{meta.get('source_input')}
- 解析后链接：{meta.get('resolved_url') or '本地文件'}
- 平台 / 作者 / 标题：{meta.get('platform') or 'local'} · {meta.get('uploader') or '未知'} · {meta.get('title') or '未获取'}
- 下载方式：{meta.get('download_method')} ｜ 本地视频：`{meta.get('local_video_path')}`
- 时长 / 分辨率 / 帧率：{v['duration_sec']}s · {v['width']}×{v['height']}（{v['aspect_ratio']}）· {v['fps_used']}fps
- 场景切换候选时间点：{cut_str or '（未检出明显硬切）'}

## 2. 关键帧拼图（先看这个，再下结论）

共 **{evidence['keyframe_count']}** 张关键帧、**{sheet_count}** 张拼图（拼图容量 {evidence['contact_sheet_cell_capacity']} ≥ 抽帧数 {evidence['keyframe_count']}）：

{sheets}

原尺寸单帧在 `frames/` 目录，文件名带精确时间戳；需要放大读字或看局部时再打开单帧。

## 3. 画面取色（✅ 画面采样实测，非 CSS 源码值）

背景边框中位色估计：`{evidence.get('background_border_estimate')}`；对比度提示：{json.dumps(evidence.get('contrast_check'), ensure_ascii=False)}

| HEX | 占比 |
|---|---|
{chr(10).join(pal_lines)}

## 4. 运动段落与缓动拟合（⚠️ 推断，待视觉复核）

> 以下全部来自二维像素光流拟合，不是源码参数。镜头运动 / 3D 透视 / 剪辑变速会污染结果。

| 编号 | 时间段 | 估计时长(ms) | 主方向 | 峰值速度位置 | 过冲 | 缓动候选 | 置信度 |
|---|---|---|---|---|---|---|---|
{chr(10).join(burst_lines) if burst_lines else '| — | — | — | 未检出显著平移段落（可能是纯形变/淡入淡出/静止展示） | — | — | 看拼图复核 | — |'}

## 5. 口播 / 字幕参数（若有转录）

{transcript if transcript.strip() else '（暂无 transcript.txt；若音轨含讲解且已导出 wav，请用 AudioTranscribe 转录后保存到本目录 transcript.txt，再跑 summarize）'}

## 6. 视觉复核区（Agent 看拼图后填写）

- [ ] **内容定性**：这是 ① 真实网页/App 录屏 ② 动效作品集（AE/C4D/剪辑包装） ③ 设计教程口播拆解 ④ 静态模板轮播 中的哪类？
- [ ] **可迁移性分级**：`web-native`（CSS/SVG/Canvas/WebGL 可原生实现） / `interaction-mechanism`（可借交互状态机与节奏） / `motion-reel-only`（仅借构图/节奏/色彩，不能当网页交互承诺）
- [ ] **版式与层级**：主视觉锚点、信息密度、栅格/留白、字阶关系（写观察到的比例，不写空话）
- [ ] **动效因果链**：触发源（滚动/点击/光标/自动/转场） → 主动作载体 → 次级联动 → 落点与停留；对应上方 M 编号
- [ ] **口播 vs 拟合核对**：口播给的具体数字与拟合是否一致？不一致以哪个为准、为什么？
- [ ] **该学什么 / 不该学什么**：借哪一层机制，拒绝哪些剪辑后期伪交互、不可复用字体/素材或商标
"""
    (item_dir / "analysis.md").write_text(md, encoding="utf-8")


def build_summary(batch_dir: Path) -> Path:
    items_meta = sorted(batch_dir.glob("*/meta.json"))
    rows = []
    wav_pending = []
    for mp in items_meta:
        item_dir = mp.parent
        meta = json.loads(mp.read_text(encoding="utf-8"))
        status = meta.get("status", "unknown")
        if status != "analyzed":
            rows.append({
                "item_id": meta.get("item_id"), "status": status,
                "source": meta.get("source_input"), "title": meta.get("title") or "—",
                "duration": "—", "sheets": "—", "bursts": "—", "dir": item_dir.name,
            })
            continue
        ev = json.loads((item_dir / "evidence.json").read_text(encoding="utf-8"))
        wav = meta.get("audio_wav")
        transcript_exists = (item_dir / "transcript.txt").is_file()
        if wav and not transcript_exists:
            wav_pending.append({"item_id": meta["item_id"], "item_dir": str(item_dir), "wav": wav})
        rows.append({
            "item_id": meta.get("item_id"), "status": status,
            "source": meta.get("source_input"), "title": meta.get("title") or "—",
            "duration": f"{ev['video']['duration_sec']:.1f}s ({ev['video']['width']}×{ev['video']['height']})",
            "sheets": f"{len(ev['contact_sheets'])} 张 / {ev['keyframe_count']} 帧",
            "bursts": len(ev.get("motion_bursts_inferred", [])),
            "dir": item_dir.name,
            "transcript": "已有 transcript.txt" if transcript_exists else ("已导出 wav 待转录" if wav else "未导出音轨"),
        })

    lines = [
        "# 短视频学习批次汇总",
        "",
        f"- 批次目录：`{batch_dir}`",
        f"- 条目总数：{len(rows)}（成功分析 {sum(1 for r in rows if r['status'] == 'analyzed')}，失败/跳过 {sum(1 for r in rows if r['status'] != 'analyzed')}）",
        "- 下一步：用 ViewImage 逐条查看 `sheets/*.jpg` 拼图 → 阅读 `transcript.txt`（若有）→ 在 `analysis.md` 第 6 节做视觉复核 → 用 `scaffold` 生成草稿并改写为十节配方。",
        "",
        "| 条目 | 状态 | 标题 | 时长/画幅 | 拼图 | 运动段 | 转录 | 证据目录 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        title = str(r["title"]).replace("|", "/")[:48]
        lines.append(f"| {r['item_id']} | {r['status']} | {title} | {r['duration']} | {r['sheets']} | {r['bursts']} | {r.get('transcript', '—')} | `{r['dir']}/analysis.md` |")

    failed = []
    for mp in items_meta:
        meta = json.loads(mp.read_text(encoding="utf-8"))
        if meta.get("status") != "analyzed":
            failed.append(f"- `{meta['item_id']}` `{meta.get('source_input')}`：{meta.get('error_summary', status_text(meta))}\n  - 补救：{meta.get('recovery_hint', '改用本地 mp4 或显式 Cookie 重跑该条')}")
    if failed:
        lines += ["", "## 未完成条目（不要当作已学习！）", ""] + failed

    out = batch_dir / "batch-summary.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (batch_dir / "pending_transcription.json").write_text(json.dumps(wav_pending, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def status_text(meta: dict[str, Any]) -> str:
    return meta.get("status", "unknown")


def cmd_run(args: argparse.Namespace) -> int:
    specs = collect_input_specs(args.inputs, args.links_file)
    if not specs:
        print("No URLs or local video files found.", file=sys.stderr)
        return 3
    out_root = Path(args.out_dir).resolve() if args.out_dir else default_cache_root()
    batch_id = args.batch_id or time.strftime("batch-%Y%m%d-%H%M%S")
    batch_dir = out_root / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)
    (batch_dir / "batch.json").write_text(json.dumps({"batch_id": batch_id, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "specs": specs}, ensure_ascii=False, indent=2), encoding="utf-8")
    local_dir = Path(args.local_dir).expanduser().resolve() if args.local_dir else None

    ok_count = 0
    for idx, spec in enumerate(specs, start=1):
        item_id = f"{idx:02d}-{spec['key'][:28]}"
        item_dir = batch_dir / item_id
        item_dir.mkdir(parents=True, exist_ok=True)
        meta: dict[str, Any] = {
            "item_id": item_id,
            "source_input": spec.get("url") if spec["kind"] == "url" else spec["path"],
            "platform": spec.get("platform", "local"),
            "status": "pending",
        }
        if spec["kind"] == "local":
            video_path = Path(spec["path"])
            if not video_path.is_file():
                meta.update({"status": "missing_local_file", "error_summary": "本地文件不存在", "recovery_hint": "检查路径后重跑"})
                (item_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                continue
            meta["local_video_path"] = str(video_path)
            meta["download_method"] = "local-file"
            meta["title"] = video_path.stem
        else:
            url = spec["url"]
            resolved = resolve_redirect(url)
            meta["resolved_url"] = resolved
            m = re.search(r"/(?:video|note)/(\d+)", resolved)
            if m:
                meta["external_id"] = m.group(1)
            dl = download_with_ytdlp(url, item_dir, args)
            meta["download_result"] = {k: v for k, v in dl.items() if k != "info"}
            if not dl["ok"]:
                fallback = match_local_drop(local_dir, url, resolved, str(meta.get("external_id") or spec["key"]))
                if fallback:
                    video_path = fallback
                    meta["download_method"] = "local-drop-match"
                    meta["local_video_path"] = str(video_path)
                    meta["fallback_note"] = dl.get("error", "")[-600:]
                else:
                    err_short = dl.get("error", "")
                    # 提取 yt-dlp 的 ERROR 行方便阅读
                    err_lines = [ln for ln in err_short.splitlines() if "ERROR" in ln]
                    meta.update({
                        "status": "download_failed",
                        "error_summary": (err_lines[-1][:300] if err_lines else err_short[-300:]).strip(),
                        "recovery_hint": dl.get("recovery_hint"),
                    })
                    (item_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"[{idx}/{len(specs)}] FAILED download {url}: {meta['error_summary'][:120]}", flush=True)
                    continue
            else:
                video_path = dl["video_path"]
                info = dl.get("info") or {}
                meta["download_method"] = "yt-dlp"
                meta["local_video_path"] = str(video_path)
                meta["title"] = info.get("title") or ""
                meta["uploader"] = info.get("uploader") or info.get("channel") or ""
                meta["description"] = info.get("description") or ""
                meta["tags"] = info.get("tags") or []
                meta["aweme_id"] = info.get("id") or ""

        try:
            res = analyze_video_file(video_path, item_dir, args)
            meta["status"] = "analyzed"
            meta["audio_wav"] = res["audio_wav"]
            meta["duration_sec"] = res["evidence"]["video"]["duration_sec"]
            (item_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            transcript_file = item_dir / "transcript.txt"
            transcript = transcript_file.read_text(encoding="utf-8") if transcript_file.is_file() else ""
            write_item_markdown(item_dir, meta, res["evidence"], transcript)
            ok_count += 1
            print(f"[{idx}/{len(specs)}] OK {item_id} -> {len(res['evidence']['contact_sheets'])} sheets, {len(res['evidence']['motion_bursts_inferred'])} motion bursts", flush=True)
        except Exception as exc:
            meta.update({"status": "analysis_failed", "error_summary": f"{type(exc).__name__}: {exc}", "recovery_hint": "确认视频编码可被 OpenCV 解码（必要时用 ffmpeg 转 H.264 mp4）后重跑"})
            (item_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{idx}/{len(specs)}] ANALYSIS FAILED {item_id}: {exc}", flush=True)

    summary_path = build_summary(batch_dir)
    if ok_count == 0:
        next_step = "本批 0 条成功：先看 batch-summary.md「未完成条目」处理 Fresh cookies / 手动下载 mp4 后再重跑；现在不得进入学习或写配方步骤。"
    elif ok_count < len(specs):
        next_step = f"部分成功（{ok_count}/{len(specs)}）：失败条目见 batch-summary.md 未冒充学会；成功条目可做 AudioTranscribe（若有 wav）→ summarize → ViewImage 看拼图复核 → scaffold"
    else:
        next_step = "AudioTranscribe 处理 pending_transcription.json 里的 wav（无此工具按跨 runtime 降级注明）→ 写回各目录 transcript.txt → 运行 summarize → ViewImage 看拼图做视觉复核 → scaffold 生成配方草稿"
    print(json.dumps({
        "batch_dir": str(batch_dir),
        "summary": str(summary_path),
        "analyzed": ok_count,
        "total": len(specs),
        "next_step": next_step,
    }, ensure_ascii=False, indent=2))
    if ok_count == 0:
        return 3
    return 0 if ok_count == len(specs) else 2


def cmd_summarize(args: argparse.Namespace) -> int:
    batch_dir = Path(args.batch_dir).resolve()
    for item_dir in sorted(p for p in batch_dir.iterdir() if p.is_dir() and (p / "meta.json").is_file()):
        mp = item_dir / "meta.json"
        meta = json.loads(mp.read_text(encoding="utf-8"))
        ep = item_dir / "evidence.json"
        if meta.get("status") == "analyzed" and ep.is_file():
            ev = json.loads(ep.read_text(encoding="utf-8"))
            tf = item_dir / "transcript.txt"
            tr = tf.read_text(encoding="utf-8") if tf.is_file() else ""
            write_item_markdown(item_dir, meta, ev, tr)
    out = build_summary(batch_dir)
    print(str(out))
    return 0


SCAFFOLD_SECTIONS = """
## ⚠️ 提取边界

| 标记 | 含义 | 本条使用情况 |
|---|---|---|
| ✅ **画面实测** | 关键帧像素取色 / 版式量测（视频帧证据） | （填哪些参数来自画面） |
| ✅ **口播参数** | 教程作者明确口述的时长 / 缓动 / 数值 | （填 transcript.txt 原话时间点；没有则写无） |
| ⚠️ **推断** | 光流拟合或模型补全的候选参数 | （填拟合项，禁止写成原站实测 CSS） |

**能确认的**：…
**没能确认的**：…（原工程 CSS 源码、真实交互触发条件、未展示断点）

## 0. 一句话

**…**（用一句人话写清这套动效/版式的核心机制，不堆形容词）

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
  --dur-enter:…ms;
  --ease-enter:cubic-bezier(…);
  --sans:"PingFang SC","Microsoft YaHei",sans-serif;
}
```

**字阶**：…（注明视频里是按像素比例估算还是口播给定）
**背景降级**：…（视频若依赖深色氛围/噪点/光晕，写明无 WebGL 时的 CSS 等价物与低端机降级）

## 3. 版式骨架

```
（区块顺序 + 空间比例 + 重轻节奏；若原片只有单屏，写清单屏三层视觉锚点）
```

## 4. 组件配方（8–12 个；视频未出现的组件标注为「配套补全 ⚠️ 推断」，不冒充原片）

```css
/* 按钮 / 卡片 / 标签 / 输入框 / 导航 / 进度反馈 … 只给决定气质的那几行 */
```

## 5. 动效系统（只留一条主时间轴）

- **触发源**：…（滚动 / 点击 / hover / 页面载入 / 卡片展开 —— 若原片是剪辑切镜，改写成网页可实现的触发器并标 ⚠️ 改写）
- **主时间轴**：入场 `…ms`，缓动 `…`；逐元素 stagger `…ms`；次元素延迟 `…ms`
- **GSAP 翻译**：`gsap: "…"`（若实现栈选 GSAP）
- **Motion 翻译**：`ease: […]` / spring 参数 `stiffness / damping / mass`（若实现栈选 Motion —— 同一页面二选一，不混装）
- **hover / 反馈规则**：…
- ** prefers-reduced-motion 降级**：关闭位移/缩放/视差，只保留 ≤150ms 透明度渐变

## 6. 文案节奏

eyebrow / 标题 / 副文 / 卡片 / CTA 的字数与句式规范（参考画面字数密度；不要照抄原作者文案）

## 7. 别抄的部分

- **剪辑后期伪交互**：…（AE 摄像机飞行、后期遮罩转场、非实时渲染，不要当成前端必须逐像素复刻的交互承诺）
- 字体 / 插画 / 商标 / 原站文案：只借机制，不搬运资产。
- 性能与对比度陷阱：…

## 8. 适用 / 不适用

- **适用**：…
- **不适用**：…

## 9. 给 AI 的提示词

> …（一段可直接给实现层的中文 prompt：写清触发器、时长、缓动、token 色板角色、禁止项与 reduced-motion）

## 10. 模板（可选）

`{template_name}`（可空）：单文件、零外部依赖、移动端可用、`prefers-reduced-motion` 降级；文件头注释写「改哪三处换品牌」。
"""


def yaml_str(value: str) -> str:
    """JSON 双引号字符串是合法 YAML flow scalar，避免冒号/井号破坏头部。"""
    return json.dumps(value, ensure_ascii=False)


def cmd_scaffold(args: argparse.Namespace) -> int:
    item_dir = Path(args.item_dir).resolve()
    meta = json.loads((item_dir / "meta.json").read_text(encoding="utf-8"))
    ev = json.loads((item_dir / "evidence.json").read_text(encoding="utf-8"))
    slug = args.slug
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        print("slug 必须是小写字母/数字/连字符（如 spring-card-stack）", file=sys.stderr)
        return 2
    tags = [t.strip() for t in args.tags.split(",") if t.strip()][:6]
    tags_yaml = "[" + ", ".join(yaml_str(t) for t in tags) + "]"
    kind = args.kind
    source = meta.get("source_input", "")
    created = time.strftime("%Y-%m-%d")
    template_line = f"template: {slug}.html\n" if args.template else ""
    body = SCAFFOLD_SECTIONS.replace("{template_name}", f"{slug}.html" if args.template else "（本配方暂只提供参数与决策，不附模板）")

    # 预填实测色板与光流候选表，方便 Agent 对照改写（保留证据标签）
    pal_rows = "\n".join(f"<!-- 候选色 {p['hex']} 占比 {p['share_pct']}% -->" for p in ev.get("palette_measured", [])[:6])
    burst_rows = "\n".join(
        f"| 参考 M{i} | {b['duration_ms_est']}ms | `{b['direction']}` | {b['easing_estimate']} | ⚠️ 光流拟合，待复核 |"
        for i, b in enumerate(ev.get("motion_bursts_inferred", [])[:6], start=1)
    )
    body = body.replace("**能确认的**：…", f"**能确认的**（来自关键帧与统计）：\n{pal_rows}\n<!-- 运动候选（复核后再转正）：\n{burst_rows}\n-->")

    yaml_head = f"""---
name: {yaml_str(args.name)}
slug: {yaml_str(slug)}
kind: {kind}
source: {yaml_str(source)}
source_type: video
author: cuddles
created: {created}
status: draft
tags: {tags_yaml}
when_to_use: {yaml_str(args.when_to_use)}
summary: {yaml_str(args.summary or '（待填一句话气质描述）')}
evidence_dir: {yaml_str(item_dir.as_posix())}
{template_line}---"""

    out_dir = Path(args.out_dir).resolve() if args.out_dir else item_dir.parent / "staging-recipes"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{slug}.md"
    if out_path.exists() and not args.force:
        print(f"Refusing to overwrite existing scaffold: {out_path} (pass --force to replace)", file=sys.stderr)
        return 2
    out_path.write_text(yaml_head + "\n" + f"# 配方草稿 · {args.name}\n" + body, encoding="utf-8")
    print(str(out_path))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="frontend-hub video -> design/motion evidence pipeline")
    sub = p.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="解析分享文案/链接文件为去重队列（不联网）")
    p_parse.add_argument("inputs", nargs="*", help="URL、抖音分享文案、本地视频文件或目录")
    p_parse.add_argument("--links-file", action="append", default=[], help="链接/分享文案 txt 或 md，可多次传入")
    p_parse.add_argument("--out", help="把解析结果写入 JSON 文件")
    p_parse.set_defaults(func=cmd_parse)

    p_run = sub.add_parser("run", help="批量下载并生成证据包（支持本地 mp4 / 目录）")
    p_run.add_argument("inputs", nargs="*", help="URL、抖音分享文案、本地视频文件或目录")
    p_run.add_argument("--links-file", action="append", default=[], help="链接/分享文案文件路径，可多次传入")
    p_run.add_argument("--out-dir", help="证据批次根目录（默认 cwd/.build/frontend-hub-video 或环境变量 FRONTEND_HUB_VIDEO_CACHE）")
    p_run.add_argument("--batch-id", help="自定义批次目录名（默认按时间生成）")
    p_run.add_argument("--local-dir", help="手动下载 mp4 的兜底目录（下载失败时按视频 ID / 文件名匹配）")
    p_run.add_argument("--cookies", help="用户显式提供的 Netscape cookies.txt 路径")
    p_run.add_argument("--cookies-from-browser", help="用户显式授权的浏览器名（如 chrome、edge），脚本绝不默认读取")
    p_run.add_argument("--format", default="best", help="yt-dlp 格式表达式（默认 best，免合并最稳）")
    p_run.add_argument("--extra-ytdlp", nargs=argparse.REMAINDER, help="追加给 yt-dlp 的额外参数（放在命令末尾）")
    p_run.add_argument("--download-timeout", type=int, default=180, help="单条链接下载超时秒数")
    p_run.add_argument("--sample-fps", type=float, default=8.0, help="关键帧候选抽样帧率上限")
    p_run.add_argument("--max-gap", type=float, default=1.2, help="相邻入选关键帧最大时间间隔（秒）")
    p_run.add_argument("--max-frames", type=int, default=120, help="单条视频最多导出的关键帧张数")
    p_run.add_argument("--frame-width", type=int, default=1280, help="导出关键帧最大宽度")
    p_run.add_argument("--motion-max-seconds", type=float, default=90.0, help="光流拟合最多分析的秒数")
    p_run.add_argument("--max-analyze-seconds", type=float, default=600.0, help="单条视频最多解码分析的秒数")
    p_run.add_argument("--extract-audio", action="store_true", help="用 ffmpeg 导出 16kHz 单声道 wav，供 AudioTranscribe 转录")
    p_run.set_defaults(func=cmd_run)

    p_sum = sub.add_parser("summarize", help="合并 transcript.txt 等更新后重生成汇总与条目报告")
    p_sum.add_argument("--batch-dir", required=True, help="批次目录路径")
    p_sum.set_defaults(func=cmd_summarize)

    p_sc = sub.add_parser("scaffold", help="从已分析条目生成十节齐全的视频配方草稿（写 staging）")
    p_sc.add_argument("--item-dir", required=True, help="单条证据目录（含 meta.json 与 evidence.json）")
    p_sc.add_argument("--name", required=True, help="配方中文名")
    p_sc.add_argument("--slug", required=True, help="小写连字符 slug")
    p_sc.add_argument("--kind", default="motion", choices=["motion", "hybrid", "site"], help="motion=动效交互配方，hybrid=版式+动效，site=偏整站视觉配方")
    p_sc.add_argument("--tags", default="视频提取,动效", help="逗号分隔标签")
    p_sc.add_argument("--when-to-use", required=True, help="什么任务该选它（一句话）")
    p_sc.add_argument("--summary", default="", help="一句话气质描述")
    p_sc.add_argument("--template", action="store_true", help="草稿里登记同名 html 模板文件名")
    p_sc.add_argument("--out-dir", help="草稿输出目录（默认批次下 staging-recipes/）")
    p_sc.add_argument("--force", action="store_true", help="覆盖已存在的同名草稿")
    p_sc.set_defaults(func=cmd_scaffold)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
