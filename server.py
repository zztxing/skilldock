#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SkillDock - 本地 Skill 控制台
零依赖，仅使用 Python 标准库。
启动: python server.py [--port 8765] [--no-browser]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = "SkillDock"
FROZEN = bool(getattr(sys, "frozen", False))
BUNDLE = Path(getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parent)


def _read_builtin_version() -> tuple[str, str]:
    """版本号唯一数据源：读取随程序内置的 VERSION.json。

    优先级：打包内嵌目录（_MEIPASS）> 源码目录 > 兜底常量。
    这样每次更新只需改 VERSION.json 并重新打包，全系统版本号自动同步。
    """
    candidates = [BUNDLE / "VERSION.json", Path(__file__).resolve().parent / "VERSION.json"]
    for vf in candidates:
        try:
            data = json.loads(vf.read_text(encoding="utf-8"))
            ver = str(data.get("version") or "").strip()
            if ver:
                return ver, str(data.get("build") or "").strip()
        except Exception:
            continue
    return "2.0.0", "2026-12-14"


APP_VERSION, BUILD_DATE = _read_builtin_version()

# 更新检查：GitHub 仓库（开源发布后指向 zztxing/skilldock）
# 可通过 settings.json 的 updateRepo 覆盖，便于发布前指向任意仓库。
UPDATE_REPO_DEFAULT = "zztxing/skilldock"
UPDATE_API = "https://api.github.com/repos/%s/releases/latest"


def _writable_dir(p: Path) -> bool:
    try:
        p.mkdir(parents=True, exist_ok=True)
        t = p / (".write_test_%d" % os.getpid())
        t.write_text("ok", encoding="utf-8")
        t.unlink()
        return True
    except Exception:
        return False


def _app_home() -> Path:
    """安装目录（数据根目录）。优先级：环境变量 > exe 所在目录 > 源码目录 > 用户数据目录。"""
    env = os.environ.get("SKILLDOCK_HOME", "").strip()
    if env:
        p = Path(env).expanduser()
        if _writable_dir(p):
            return p
    candidates = [Path(sys.executable).resolve().parent] if FROZEN else [Path(__file__).resolve().parent]
    for p in candidates:
        if _writable_dir(p):
            return p
    p = Path(os.environ.get("LOCALAPPDATA") or str(Path.home())) / "SkillDock"
    p.mkdir(parents=True, exist_ok=True)
    return p


APP_HOME = _app_home()
STATIC = BUNDLE / "static"                 # 界面资源：打包时内嵌在 exe 中
DATA = APP_HOME / "data"
BACKUP_DIR = DATA / "backup"
CACHE_DIR = DATA / "cache"
DOWNLOADS = APP_HOME / "downloads"         # 网络下载的技能包存放目录
CONFIG_FILE = APP_HOME / "agents.json"
VERSION_FILE = APP_HOME / "VERSION.json"
BACKUP_INDEX = DATA / "backup.json"
ACTIVITY_FILE = DATA / "activity.json"
SETTINGS_FILE = DATA / "settings.json"

# 下载目录可由安装向导写入 settings.json，或用环境变量覆盖
try:
    _custom_dl = os.environ.get("SKILLDOCK_DOWNLOADS") or json.loads(
        SETTINGS_FILE.read_text(encoding="utf-8")).get("downloadDir")
    if _custom_dl:
        DOWNLOADS = Path(str(_custom_dl)).expanduser()
        if not DOWNLOADS.is_absolute():
            DOWNLOADS = (APP_HOME / DOWNLOADS).resolve()
except Exception:
    pass

for _d in (DATA, BACKUP_DIR, CACHE_DIR, DOWNLOADS):
    _d.mkdir(parents=True, exist_ok=True)

# 首次以 exe 运行时，把可编辑配置、版本文件与 logo 释放到安装目录
if FROZEN:
    for _name in ("agents.json", "logo.ico", "logo.png"):
        _src, _dst = BUNDLE / _name, APP_HOME / _name
        if _src.exists() and not _dst.exists():
            try:
                shutil.copy2(_src, _dst)
            except Exception:
                pass
# 每次启动都把内置版本号同步到安装目录的 VERSION.json（保留用户自定义目录字段），
# 保证旧版本残留不会显示过时的版本号。
try:
    _vf_data = {}
    if VERSION_FILE.exists():
        try:
            _vf_data = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        except Exception:
            _vf_data = {}
    _vf_data.update({
        "name": APP_NAME, "version": APP_VERSION, "build": BUILD_DATE,
        "installDir": str(APP_HOME), "downloadDir": str(DOWNLOADS),
    })
    VERSION_FILE.write_text(json.dumps(_vf_data, ensure_ascii=False, indent=2), encoding="utf-8")
except Exception:
    pass

HOME = Path.home()
UA = "SkillDock/%s (+local skill manager)" % APP_VERSION
_lock = threading.RLock()

# ---------------------------------------------------------------- 工具函数

def app_meta() -> dict:
    """供界面「关于 / 安装信息」显示的运行时信息。"""
    return {
        "name": APP_NAME, "version": APP_VERSION, "build": BUILD_DATE,
        "python": sys.version.split()[0], "frozen": FROZEN,
        "installDir": str(APP_HOME), "downloadDir": str(DOWNLOADS),
        "configFile": str(CONFIG_FILE), "versionFile": str(VERSION_FILE),
    }


def set_download_dir(raw: str) -> str:
    """修改下载目录并持久化到 settings.json。"""
    global DOWNLOADS
    p = Path(str(raw).strip().strip('"')).expanduser()
    if not p.is_absolute():
        p = (APP_HOME / p).resolve()
    p.mkdir(parents=True, exist_ok=True)
    cfg = read_json(SETTINGS_FILE, {})
    cfg["downloadDir"] = str(p)
    write_json(SETTINGS_FILE, cfg)
    DOWNLOADS = p
    return str(p)


def expand(p: str) -> Path:
    p = str(p).strip().replace("\\", "/")
    if p.startswith("~"):
        p = str(HOME) + p[1:]
    return Path(p)


def jdump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_json(path: Path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def write_json(path: Path, obj):
    with _lock:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def clean_val(v: str) -> str:
    v = (v or "").strip()
    if v in ("|", ">", "|-", ">-", "null", "~"):
        return ""
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        v = v[1:-1]
    return v.replace("\\n", " ").strip()


def parse_frontmatter(text: str) -> dict:
    """轻量 YAML frontmatter 解析，只取顶层 key: value。"""
    if not text.lstrip("\ufeff \n").startswith("---"):
        return {}
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip() == "---"), None)
    if start is None:
        return {}
    end = None
    for i in range(start + 1, min(len(lines), start + 90)):
        if lines[i].strip() in ("---", "..."):
            end = i
            break
    if end is None:
        return {}
    data, cur = {}, None
    for line in lines[start + 1:end]:
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*:\s*(.*)$", line)
        if m:
            cur = m.group(1)
            data[cur] = clean_val(m.group(2))
        elif cur and line[:1] in (" ", "\t") and line.strip() and not line.strip().startswith("- "):
            data[cur] = (data.get(cur, "") + " " + line.strip()).strip()
    return data


def short_desc(text: str, limit: int = 88) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return "暂无功能介绍，可在详情中查看 SKILL.md 原文。"
    # 优先第一句
    m = re.split(r"(?<=[。！？.!?])\s", text, maxsplit=1)
    s = m[0] if m and len(m[0]) >= 12 else text
    return s[:limit] + ("…" if len(s) > limit else "")


CATEGORY_RULES = [
    ("视频与影像", ["chatcut", "capcut", "剪映", "video", "影片", "分镜", "storyboard", "short-drama",
                 "短剧", "lipsync", "digital-human", "虚拟人", "transcription", "字幕", "voice", "配音",
                 "music", "配乐", "multicam", "screen-recorder", "录屏", "motion-graphics", "pixel",
                 "影片", "pv", "cinematic", "blender", "after-effects", "photoshop"]),
    ("金融与投资", ["stock", "股票", "财报", "投资", "filing", "buffett", "估值", "复盘", "选股",
                 "finance", "trading", "板块", "基金", "宏观", "capital"]),
    ("内容创作", ["wechat", "公众号", "微信", "copywriting", "文案", "script", "脚本", "writing",
               "report", "研报", "文章", "小红书", "picpost", "卡片", "story", "小说", "bookwriter"]),
    ("电商与营销", ["amazon", "电商", "ecommerce", "商品图", "listing", "brand", "品牌", "包装",
                "packaging", "competitor", "竞品", "营销", "ugc", "ad-guide", "aplus", "detail-long-image"]),
    ("设计与视觉", ["design", "ui", "ux", "视觉", "设计", "image-gen", "出图", "poster", "海报",
                "illustration", "handdrawn", "atlas", "style", "配色", "figma", "3d", "render"]),
    ("办公与文档", ["docx", "pdf", "xlsx", "sheet", "excel", "ppt", "office", "文档", "表格",
                "mindmap", "xmind", "脑图", "presentation", "slides", "email", "邮件", "doc"]),
    ("开发与工程", ["code", "dev", "engineering", "github", "mcp", "api", "cli", "sdk", "debug",
                "test", "deploy", "frontend", "backend", "refactor", "automation", "agent", "skill-creator",
                "plugin", "workflow", "browser", "scrape", "crawler"]),
    ("数据与 AI", ["data", "数据", "llm", "model", "ai-", "machine-learning", "analysis", "分析",
                "search", "检索", "knowledge", "知识库", "rag", "embedding"]),
    ("系统与效率", ["system", "系统", "security", "安全", "backup", "备份", "sync", "同步",
                "monitor", "监控", "cron", "定时任务", "file", "文件", "cleanup", "效率"]),
]
CATEGORY_MAP = {
    "engineering": "开发与工程", "finance": "金融与投资", "office-efficiency": "办公与文档",
    "content": "内容创作", "design": "设计与视觉", "video": "视频与影像",
    "ecommerce": "电商与营销", "data": "数据与 AI", "productivity": "系统与效率",
    "development": "开发与工程", "writing": "内容创作", "marketing": "电商与营销",
}
CATEGORY_COLORS = {
    "视频与影像": "#7C5CFF", "金融与投资": "#F0553D", "内容创作": "#2F7BFF",
    "电商与营销": "#FF9A3D", "设计与视觉": "#B45CFF", "办公与文档": "#00A9B7",
    "开发与工程": "#4D6BFE", "数据与 AI": "#12A87A", "系统与效率": "#8895B3",
    "其他": "#9AA5BF",
}


def guess_category(name: str, desc: str, declared: str) -> str:
    if declared:
        d = declared.strip().lower()
        if d in CATEGORY_MAP:
            return CATEGORY_MAP[d]
        for k, v in CATEGORY_MAP.items():
            if k in d:
                return v
    blob = (name + " " + desc).lower()
    best, score = "其他", 0
    for cat, kws in CATEGORY_RULES:
        s = sum(1 for kw in kws if kw in blob)
        if s > score:
            best, score = cat, s
    return best


def dir_stats(path: Path):
    files, size = 0, 0
    try:
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__")]
            for n in names:
                files += 1
                try:
                    size += (Path(root) / n).stat().st_size
                except OSError:
                    pass
                if files > 400:
                    return files, size
    except OSError:
        pass
    return files, size


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


# ---------------------------------------------------------------- 配置 / 扫描

def load_agents():
    cfg = read_json(CONFIG_FILE, {"agents": []})
    agents = cfg.get("agents", [])
    # 一次性升级：为旧配置补齐官方图标，并追加内置的其他智能体。
    # 只在首次升级时执行，之后用户删除的适配器不会被重新加回。
    marker = DATA / "agents_icons_migrated.txt"
    builtin_file = BUNDLE / "agents.json"
    if not marker.exists() and builtin_file.exists():
        try:
            builtin = read_json(builtin_file, {}).get("agents", [])
            by_id = {a.get("id"): a for a in agents}
            changed = False
            for b in builtin:
                bid = b.get("id")
                if not bid:
                    continue
                if bid not in by_id:
                    agents.append(json.loads(json.dumps(b, ensure_ascii=False)))
                    changed = True
                elif b.get("icon") and not by_id[bid].get("icon"):
                    by_id[bid]["icon"] = b["icon"]
                    changed = True
            if changed:
                save_agents(agents)
            marker.write_text("1", encoding="utf-8")
        except Exception:
            pass
    return agents


def save_agents(agents):
    cfg = read_json(CONFIG_FILE, {})
    cfg["agents"] = agents
    write_json(CONFIG_FILE, cfg)


AGENT_CACHE = {"agents": load_agents(), "ts": 0}


def get_agents(force=False):
    if force or not AGENT_CACHE["agents"]:
        AGENT_CACHE["agents"] = load_agents()
    return AGENT_CACHE["agents"]


def find_skill_files(root: Path, max_depth=3):
    """返回 root 下所有 SKILL.md 的父目录（最多 max_depth 层）。"""
    out = []
    if not root.is_dir():
        return out
    skip = {"node_modules", ".git", "__pycache__", ".venv", "venv", "dist", "build"}

    def walk(d: Path, depth: int):
        if depth > max_depth:
            return
        try:
            entries = list(os.scandir(d))
        except OSError:
            return
        has_own = any(e.name.lower() == "skill.md" and e.is_file() for e in entries)
        if has_own:
            out.append(d)
            return
        for e in entries:
            if e.is_dir(follow_symlinks=False) and e.name not in skip:
                walk(Path(e.path), depth + 1)

    walk(root, 0)
    return out


SKILL_INDEX = {"items": [], "ts": 0}
# 扫描结果磁盘缓存：关闭"启动自动扫描"时，用它让界面仍有数据（进程重启后内存缓存会丢失）
SKILL_CACHE_FILE = CACHE_DIR / "skills_index.json"


def save_skill_cache(items: list):
    """把扫描结果落盘。调用方通常已持有 _lock，因此这里直接写文件，避免重入死锁。"""
    try:
        SKILL_CACHE_FILE.write_text(
            json.dumps({"ts": time.time(), "items": items}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def load_skill_cache() -> list:
    """从磁盘缓存读取上次的扫描结果；失败返回空列表。"""
    try:
        if not SKILL_CACHE_FILE.exists():
            return []
        data = json.loads(SKILL_CACHE_FILE.read_text(encoding="utf-8"))
        items = data.get("items", [])
        return items if isinstance(items, list) else []
    except Exception:
        return []


def scan_skills(force=False) -> list:
    with _lock:
        if not force and SKILL_INDEX["items"] and time.time() - SKILL_INDEX["ts"] < 3:
            return SKILL_INDEX["items"]
        items = []
        agents = get_agents(force)
        for ag in agents:
            if ag.get("disabled"):
                continue
            readonly = {str(expand(p).resolve()).lower() for p in ag.get("readonly_paths", [])}
            for raw in ag.get("paths", []):
                root = expand(raw)
                if not root.is_dir():
                    continue
                for d in find_skill_files(root):
                    try:
                        rel = str(d.relative_to(root)).replace("\\", "/")
                    except ValueError:
                        rel = d.name
                    skill_md = d / "SKILL.md"
                    if not skill_md.exists():
                        cand = next((x for x in d.iterdir() if x.name.lower() == "skill.md"), None)
                        skill_md = cand or skill_md
                    fm, body = {}, ""
                    try:
                        txt = skill_md.read_text(encoding="utf-8", errors="replace")[:16000]
                        fm = parse_frontmatter(txt)
                        body = txt
                    except OSError:
                        pass
                    name = fm.get("name") or d.name
                    display = fm.get("display_name") or fm.get("display_name_en") or name
                    desc = fm.get("description_zh") or fm.get("description_en") or fm.get("description") or ""
                    full_desc = fm.get("description") or desc
                    cat = guess_category(name + " " + d.name, full_desc + " " + desc, fm.get("category", ""))
                    files, size = dir_stats(d)
                    try:
                        mtime = skill_md.stat().st_mtime
                    except OSError:
                        mtime = 0
                    rp = str(root.resolve()).lower()
                    is_ro = rp in readonly or any(rp.startswith(r + os.sep) for r in readonly)
                    items.append({
                        "key": f"{ag['id']}::{raw}::{rel}",
                        "id": hashlib.md5(f"{ag['id']}::{d}".encode("utf-8")).hexdigest()[:10],
                        "name": name,
                        "display": display,
                        "desc": short_desc(desc or full_desc),
                        "fullDesc": full_desc or desc,
                        "descEn": fm.get("description_en") or "",
                        "category": cat,
                        "color": CATEGORY_COLORS.get(cat, "#9AA5BF"),
                        "agentId": ag["id"],
                        "agent": ag["name"],
                        "agentColor": ag.get("color", "#5B7CFA"),
                        "path": str(d),
                        "root": str(root),
                        "rel": rel,
                        "readonly": is_ro,
                        "builtin": rel.startswith(".") or "builtin" in str(root).lower(),
                        "version": fm.get("version") or "",
                        "author": fm.get("author") or "",
                        "tools": fm.get("allowed-tools") or "",
                        "files": files,
                        "size": size,
                        "sizeText": human_size(size),
                        "mtime": mtime,
                        "mtimeText": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d") if mtime else "—",
                    })
        SKILL_INDEX["items"] = items
        SKILL_INDEX["ts"] = time.time()
        save_skill_cache(items)
        return items


def resolve_key(key: str):
    """根据 key 定位真实目录，做越权校验。"""
    for s in scan_skills():
        if s["key"] == key:
            p = Path(s["path"]).resolve()
            root = Path(s["root"]).resolve()
            if root not in p.parents and p != root:
                return None, None
            return s, p
    return None, None


def agent_install_path(agent_id: str):
    for ag in get_agents():
        if ag["id"] == agent_id:
            return expand(ag.get("install_to") or (ag.get("paths") or [""])[0])
    return None


def log_action(kind: str, text: str, extra=None):
    logs = read_json(ACTIVITY_FILE, [])
    logs.insert(0, {"t": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "kind": kind,
                    "text": text, "extra": extra or {}})
    write_json(ACTIVITY_FILE, logs[:200])


# ---------------------------------------------------------------- 安装 / 删除 / 推送

def safe_extract_zip(zf: zipfile.ZipFile, dest: Path):
    dest = dest.resolve()
    for info in zf.infolist():
        target = (dest / info.filename).resolve()
        if dest not in target.parents and target != dest:
            raise ValueError(f"ZIP 内含非法路径: {info.filename}")
    zf.extractall(dest)


def locate_skill_root(base: Path) -> Path | None:
    """在解压目录里找到含 SKILL.md 的最合适的根目录。"""
    if (base / "SKILL.md").exists():
        return base
    cands = [p.parent for p in base.rglob("SKILL.md") if p.is_file()][:20]
    if not cands:
        return None
    # 优先层级最浅的
    cands.sort(key=lambda p: len(p.parts))
    return cands[0]


def install_skill_dir(src: Path, target_root: Path, folder_name: str, force=False):
    if not src or not src.is_dir():
        raise ValueError("源目录不存在")
    target_root.mkdir(parents=True, exist_ok=True)
    dst = target_root / folder_name
    if dst.exists():
        if not force:
            raise FileExistsError(folder_name)
        shutil.rmtree(dst)
    try:
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", ".git", "node_modules"))
    except Exception:
        # 复制中途失败时清掉半成品，避免留下无法再次安装的残目录
        if dst.exists():
            shutil.rmtree(dst, ignore_errors=True)
        raise
    return dst


def safe_folder_name(name: str) -> str:
    name = re.sub(r"[^\w\u4e00-\u9fff.\-]", "-", str(name)).strip("-.")
    return name[:80] or "new-skill"


def http_get(url: str, timeout=20, headers=None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _ver_tuple(v: str) -> tuple[int, ...]:
    """把 '2.0.1' / 'v2.0.1' 解析成可比较的整数元组。"""
    nums = re.findall(r"\d+", str(v))
    return tuple(int(x) for x in nums[:3]) or (0,)


def check_update() -> dict:
    """向 GitHub 查询最新 Release，与本地版本比较。离线时返回可读错误，不抛异常。"""
    settings = read_json(SETTINGS_FILE, {})
    repo = str(settings.get("updateRepo") or UPDATE_REPO_DEFAULT).strip() or UPDATE_REPO_DEFAULT
    api = UPDATE_API % repo
    page = "https://github.com/%s/releases/latest" % repo
    result = {
        "repo": repo, "page": page, "current": APP_VERSION, "latest": "",
        "hasUpdate": False, "error": "", "notes": "", "published": "", "asset": "",
    }
    try:
        raw = http_get(api, timeout=10, headers={"Accept": "application/vnd.github+json"})
        data = json.loads(raw.decode("utf-8"))
        tag = str(data.get("tag_name") or "")
        latest = tag.lstrip("vV").strip()
        result["latest"] = latest
        result["hasUpdate"] = _ver_tuple(latest) > _ver_tuple(APP_VERSION)
        result["published"] = str(data.get("published_at") or "")[:10]
        result["notes"] = str(data.get("body") or "")[:600]
        assets = data.get("assets") or []
        # 优先挑「桌面版安装版」exe（GitHub 会把中文名规范化成 '-'，故按英文名识别），
        # 其次桌面便携版、浏览器版，最后任意 exe。避免误选浏览器版。
        def _pick(keys):
            for a in assets:
                n = str(a.get("name", "")).lower()
                if n.endswith(".exe") and all(k in n for k in keys):
                    return a
            return None
        exe = (_pick(["desktop", "setup"])
               or _pick(["desktop", "portable"])
               or next((a for a in assets if str(a.get("name", "")).lower().endswith("安装版.exe")), None)
               or _pick(["browser", "setup"])
               or next((a for a in assets if str(a.get("name", "")).lower().endswith(".exe")), None))
        if exe:
            result["asset"] = str(exe.get("browser_download_url") or "")
        result["page"] = str(data.get("html_url") or page)
    except Exception as e:
        result["error"] = "检查更新失败：%s" % e
    return result


# ---------------------------------------------------------------- 网络资源

SKILLHUB_SEARCH = "https://api.skillhub.cn/api/v1/search"
SKILLHUB_DOWNLOAD = "https://api.skillhub.cn/api/v1/download"
SKILLHUB_COS = "https://skillhub-1388575217.cos.ap-guangzhou.myqcloud.com/skills/{slug}.zip"
GITHUB_SEARCH = "https://api.github.com/search/repositories"

FEATURED = [
    {"slug": "", "name": "Anthropic 官方 Skills", "desc": "官方示例技能集合：文档处理、PDF、前端设计等，适合作为模板参考。",
     "category": "office", "source": "github", "repo": "anthropics/skills", "stars": "官方", "downloads": 0},
    {"slug": "", "name": "Awesome Claude Skills", "desc": "社区维护的 Claude Skills 精选清单，覆盖大量实用场景。",
     "category": "collection", "source": "github", "repo": "ComposioHQ/awesome-claude-skills", "stars": "精选", "downloads": 0},
]


def market_search(query: str, source: str = "skillhub", limit: int = 24):
    q = (query or "").strip()
    if source == "github":
        return github_search(q or "claude skills", limit)
    url = SKILLHUB_SEARCH + "?" + urllib.parse.urlencode({"q": q, "limit": limit})
    try:
        data = json.loads(http_get(url, timeout=18).decode("utf-8", "replace"))
        rows = data.get("results", []) or []
    except Exception as e:
        return {"ok": False, "error": f"SkillHub 搜索失败：{e}", "items": FEATURED, "source": "featured"}
    items = []
    for r in rows:
        ns = r.get("namespace") or {}
        items.append({
            "slug": r.get("slug") or r.get("publicSlug") or "",
            "namespace": ns.get("handle") or r.get("owner_name") or "",
            "version": r.get("version") or "",
            "name": r.get("displayName") or r.get("name") or r.get("slug") or "未命名",
            "desc": r.get("description_zh") or r.get("description") or r.get("summary") or "",
            "category": r.get("category") or "",
            "downloads": int(r.get("downloads") or 0),
            "installs": int(r.get("installs") or 0),
            "stars": r.get("stars") or 0,
            "icon": r.get("icon_url") or "",
            "homepage": r.get("homepage") or "",
            "owner": r.get("owner_name") or ns.get("displayName") or "",
            "source": "skillhub",
        })
    return {"ok": True, "items": items, "source": "skillhub", "total": len(items)}


def github_search(query: str, limit: int = 20):
    url = GITHUB_SEARCH + "?" + urllib.parse.urlencode({
        "q": f"{query} skills in:name,description", "per_page": min(limit, 30), "sort": "stars"})
    try:
        data = json.loads(http_get(url, timeout=18, headers={"Accept": "application/vnd.github+json"}).decode("utf-8", "replace"))
        rows = data.get("items", []) or []
    except Exception as e:
        return {"ok": False, "error": f"GitHub 搜索失败：{e}", "items": FEATURED, "source": "featured"}
    items = []
    for r in rows:
        items.append({
            "slug": r.get("full_name") or "", "namespace": "", "version": "",
            "name": r.get("name") or "", "desc": r.get("description") or "GitHub 上的 Skill 资源仓库",
            "category": "github", "downloads": 0, "installs": 0,
            "stars": int(r.get("stargazers_count") or 0), "icon": "",
            "homepage": r.get("html_url") or "", "owner": (r.get("owner") or {}).get("login", ""),
            "source": "github", "default_branch": r.get("default_branch") or "main",
        })
    return {"ok": True, "items": items, "source": "github", "total": len(items)}


def keep_download(blob: bytes, item: dict):
    """把下载到的原始 ZIP 留存到「下载目录」，便于离线复用与转发。"""
    try:
        base = re.sub(r"[^A-Za-z0-9._-]+", "_",
                      (item.get("slug") or item.get("name") or "skill")).strip("_")[:70]
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = DOWNLOADS / ("%s_%s.zip" % (base, stamp))
        target.write_bytes(blob)
        return target
    except Exception:
        return None


def list_downloads():
    out = []
    try:
        for f in sorted(DOWNLOADS.iterdir(), key=lambda x: -x.stat().st_mtime)[:60]:
            if f.is_file():
                st = f.stat()
                out.append({"name": f.name, "size": st.st_size, "mtime": st.st_mtime})
    except Exception:
        pass
    return out


def download_market(item: dict) -> Path:
    """下载远程资源，返回含 SKILL.md 的临时目录。"""
    tmp = CACHE_DIR / ("dl_" + str(int(time.time() * 1000)))
    tmp.mkdir(parents=True, exist_ok=True)
    src = item.get("source")
    if src == "github":
        repo = item.get("slug") or item.get("repo") or ""
        branch = item.get("default_branch") or "main"
        urls = [f"https://codeload.github.com/{repo}/zip/refs/heads/{branch}",
                f"https://codeload.github.com/{repo}/zip/refs/heads/master"]
        blob = None
        for u in urls:
            try:
                blob = http_get(u, timeout=45)
                break
            except Exception:
                continue
        if blob is None:
            raise ValueError(f"无法下载仓库 {repo} 的 ZIP")
    else:
        slug = item.get("slug") or item.get("name") or ""
        params = {"slug": slug}
        if item.get("namespace"):
            params["namespace"] = item["namespace"]
        if item.get("version"):
            params["version"] = item["version"]
        urls = [SKILLHUB_DOWNLOAD + "?" + urllib.parse.urlencode(params),
                SKILLHUB_COS.format(slug=urllib.parse.quote(slug))]
        blob = None
        for u in urls:
            try:
                b = http_get(u, timeout=45)
                if b[:2] == b"PK":
                    blob = b
                    break
            except Exception:
                continue
        if blob is None:
            raise ValueError(f"无法下载 {slug}，可能该资源需要登录或已下架")
    keep_download(blob, item)
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            safe_extract_zip(zf, tmp)
    except zipfile.BadZipFile:
        raise ValueError("下载内容不是有效的 ZIP 包")
    root = locate_skill_root(tmp)
    if root is None:
        # 没有 SKILL.md 时，把整个仓库当成一个技能（生成最小 SKILL.md）
        sub = [p for p in tmp.iterdir() if p.is_dir()]
        root = sub[0] if len(sub) == 1 else tmp
        (root / "SKILL.md").write_text(
            f"---\nname: {item.get('name','imported')}\ndescription: {item.get('desc','')[:300]}\n---\n\n"
            f"# {item.get('name','Imported')}\n\n从网络资源导入。\n", encoding="utf-8")
    return root


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if "--verbose" in sys.argv:
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def ok(self, obj):
        self._send(200, jdump({"ok": True, **obj}))

    def fail(self, msg, code=400):
        self._send(code, jdump({"ok": False, "error": str(msg)}))

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    # ---- GET
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, qs = u.path, urllib.parse.parse_qs(u.query)
        try:
            if p in ("/", "/index.html"):
                return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            if p in ("/app.css", "/app.js", "/i18n.js", "/favicon.svg"):
                f = STATIC / p.lstrip("/")
                ct = {"app.css": "text/css; charset=utf-8", "app.js": "application/javascript; charset=utf-8",
                      "i18n.js": "application/javascript; charset=utf-8",
                      "favicon.svg": "image/svg+xml"}.get(p.lstrip("/"), "text/plain; charset=utf-8")
                return self._send(200, f.read_bytes(), ct)
            if p.startswith("/icons/"):
                name = p[len("/icons/"):]
                # 仅允许纯文件名，防止路径穿越
                if name and re.fullmatch(r"[A-Za-z0-9._-]+", name) and not name.startswith("."):
                    f = STATIC / "icons" / name
                    if f.is_file():
                        ct = "image/svg+xml" if f.suffix.lower() == ".svg" else "image/png"
                        return self._send(200, f.read_bytes(), ct)
                return self.fail("图标不存在", 404)
            if p in ("/logo.png", "/favicon.ico"):
                name = "logo.png" if p == "/logo.png" else "logo.ico"
                f = APP_HOME / name
                if not f.exists():
                    f = BUNDLE / name
                if not f.exists():
                    return self.fail("Logo 不存在", 404)
                ct = "image/png" if p == "/logo.png" else "image/x-icon"
                return self._send(200, f.read_bytes(), ct)
            if p == "/api/state":
                return self.api_state()
            if p == "/api/detail":
                return self.api_detail(qs.get("key", [""])[0])
            if p == "/api/market/search":
                return self.ok({"data": market_search(qs.get("q", [""])[0], qs.get("source", ["skillhub"])[0],
                                                      int(qs.get("limit", ["24"])[0]))})
            if p == "/api/settings":
                return self.ok({"data": read_json(SETTINGS_FILE, {"theme": "light", "defaultAgent": "workbuddy"})})
            if p == "/api/backups":
                return self.ok({"data": read_json(BACKUP_INDEX, [])})
            if p == "/api/downloads":
                return self.ok({"dir": str(DOWNLOADS), "data": list_downloads(),
                                "meta": app_meta()})
            if p == "/api/logs":
                return self.ok({"data": read_json(ACTIVITY_FILE, [])[:60]})
            if p == "/api/health":
                return self.ok(app_meta())
            if p == "/api/update/check":
                return self.ok(check_update())
            return self.fail("Not Found", 404)
        except Exception as e:
            traceback.print_exc()
            return self.fail(e, 500)

    # ---- POST
    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        b = self.body()
        try:
            if p == "/api/scan":
                items = scan_skills(True)
                return self.ok({"count": len(items)})
            if p == "/api/delete":
                return self.api_delete(b)
            if p == "/api/push":
                return self.api_push(b)
            if p == "/api/install":
                return self.api_install(b)
            if p == "/api/market/install":
                return self.api_market_install(b)
            if p == "/api/agents":
                return self.api_agents(b)
            if p == "/api/mkdir":
                return self.api_mkdir(b)
            if p == "/api/restore":
                return self.api_restore(b)
            if p == "/api/purge":
                return self.api_purge(b)
            if p == "/api/open":
                return self.api_open(b)
            if p == "/api/discover-local":
                return self.ok({"data": discover_local()})
            if p == "/api/quit":
                threading.Timer(0.45, lambda: os._exit(0)).start()
                return self.ok({"message": "本地服务已停止"})
            if p == "/api/settings":
                # 合并式写入：主题 / 默认目标 / 语言 / 下载目录互不覆盖
                patch = dict(b.get("data") or b)
                data = read_json(SETTINGS_FILE, {})
                if not isinstance(data, dict):
                    data = {}
                data.update(patch)
                if patch.get("downloadDir"):
                    data["downloadDir"] = set_download_dir(patch["downloadDir"])
                write_json(SETTINGS_FILE, data)
                return self.ok({"downloadDir": str(DOWNLOADS), "data": data})
            return self.fail("Not Found", 404)
        except FileExistsError as e:
            return self._send(409, jdump({"ok": False, "conflict": True, "error": f"目标已存在同名 Skill：{e}"}))
        except Exception as e:
            traceback.print_exc()
            return self.fail(e, 500)

    # ---- API 实现
    def api_state(self):
        items = scan_skills()
        agents = get_agents()
        by_agent = {}
        by_cat = {}
        for s in items:
            by_agent[s["agentId"]] = by_agent.get(s["agentId"], 0) + 1
            by_cat[s["category"]] = by_cat.get(s["category"], 0) + 1
        alist = []
        for ag in agents:
            roots = [expand(x) for x in ag.get("paths", [])]
            exists = any(r.is_dir() for r in roots)
            alist.append({**ag, "count": by_agent.get(ag["id"], 0),
                          "online": exists,
                          "pathText": " / ".join(str(r) for r in roots)})
        cats = [{"name": k, "count": v, "color": CATEGORY_COLORS.get(k, "#9AA5BF")}
                for k, v in sorted(by_cat.items(), key=lambda x: -x[1])]
        self.ok({
            "skills": items, "agents": alist, "categories": cats,
            "stats": {"total": len(items), "agents": sum(1 for a in alist if a["online"]),
                      "agentsAll": len(alist), "categories": len(cats),
                      "files": sum(s["files"] for s in items),
                      "bytes": sum(s["size"] for s in items)},
            "logs": read_json(ACTIVITY_FILE, [])[:8],
            "meta": app_meta(),
            "scannedAt": datetime.now().strftime("%H:%M:%S"),
        })

    def api_detail(self, key):
        s, path = resolve_key(key)
        if not s:
            return self.fail("Skill 不存在", 404)
        f = path / "SKILL.md"
        if not f.exists():
            f = next((x for x in path.iterdir() if x.name.lower() == "skill.md"), None)
        text = f.read_text(encoding="utf-8", errors="replace")[:60000] if f else "（缺少 SKILL.md）"
        files = []
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__")]
            for n in names[:40]:
                fp = Path(root) / n
                files.append(str(fp.relative_to(path)).replace("\\", "/"))
            if len(files) > 60:
                break
        self.ok({"skill": s, "markdown": text, "files": files[:60]})

    def api_delete(self, b):
        s, path = resolve_key(b.get("key", ""))
        if not s:
            return self.fail("Skill 不存在", 404)
        if s["readonly"] or s["builtin"]:
            return self.fail("内置 / 只读目录不允许删除，可改用「推送」复制到其他智能体", 403)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = f"{stamp}__{s['agentId']}__{safe_folder_name(path.name)}"
        dst = BACKUP_DIR / name
        shutil.move(str(path), str(dst))
        idx = read_json(BACKUP_INDEX, [])
        idx.insert(0, {"id": name, "name": s["display"], "agentId": s["agentId"],
                       "agent": s["agent"], "from": str(path), "root": s["root"],
                       "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "size": s["size"]})
        write_json(BACKUP_INDEX, idx[:100])
        log_action("delete", f"已从 {s['agent']} 移除「{s['display']}」（已进回收站）")
        scan_skills(True)
        return self.ok({"message": "已移入回收站，可随时恢复"})

    def api_restore(self, b):
        bid = b.get("id", "")
        idx = read_json(BACKUP_INDEX, [])
        rec = next((x for x in idx if x["id"] == bid), None)
        if not rec:
            return self.fail("备份记录不存在", 404)
        src = BACKUP_DIR / bid
        if not src.is_dir():
            return self.fail("备份文件已不存在", 404)
        dst = Path(rec["from"])
        if dst.exists():
            return self.fail("原位置已有同名目录，请先改名或删除", 409)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        write_json(BACKUP_INDEX, [x for x in idx if x["id"] != bid])
        log_action("restore", f"已恢复「{rec['name']}」到 {rec['agent']}")
        scan_skills(True)
        return self.ok({"message": "已恢复"})

    def api_purge(self, b):
        bid = b.get("id", "")
        idx = read_json(BACKUP_INDEX, [])
        src = BACKUP_DIR / bid
        if src.is_dir():
            shutil.rmtree(src)
        write_json(BACKUP_INDEX, [x for x in idx if x["id"] != bid])
        return self.ok({"message": "已永久删除"})

    def api_push(self, b):
        s, path = resolve_key(b.get("key", ""))
        if not s:
            return self.fail("源 Skill 不存在", 404)
        target = agent_install_path(b.get("target", ""))
        if not target:
            return self.fail("目标智能体不存在", 404)
        if str(target.resolve()) == str(Path(s["root"]).resolve()):
            return self.fail("源和目标在同一个目录，无需推送", 400)
        dst = install_skill_dir(path, target, safe_folder_name(path.name), bool(b.get("force")))
        scan_skills(True)
        ag = next((a for a in get_agents() if a["id"] == b.get("target")), {})
        log_action("push", f"「{s['display']}」已从 {s['agent']} 推送到 {ag.get('name', b.get('target'))}")
        return self.ok({"message": f"已推送到 {ag.get('name', b.get('target'))}", "path": str(dst)})

    def api_install(self, b):
        kind = b.get("source", "")
        target = agent_install_path(b.get("target", ""))
        if not target:
            return self.fail("目标智能体不存在", 404)
        tmp = CACHE_DIR / ("in_" + str(int(time.time() * 1000)))
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            if kind == "dir":
                src = expand(b.get("value", ""))
                root = locate_skill_root(src)
                if not root:
                    raise ValueError("所选目录内找不到 SKILL.md")
            elif kind in ("zip", "url"):
                if kind == "zip":
                    blob = Path(expand(b.get("value", ""))).read_bytes()
                else:
                    blob = http_get(b.get("value", ""), timeout=40)
                with zipfile.ZipFile(io.BytesIO(blob)) as zf:
                    safe_extract_zip(zf, tmp)
                root = locate_skill_root(tmp)
                if not root:
                    raise ValueError("压缩包内找不到 SKILL.md")
            else:
                raise ValueError("不支持的安装来源")
            folder = safe_folder_name(b.get("name") or root.name)
            dst = install_skill_dir(root, target, folder, bool(b.get("force")))
        finally:
            pass
        scan_skills(True)
        log_action("install", f"已安装「{folder}」到本地技能库")
        return self.ok({"message": "安装完成", "path": str(dst)})

    def api_market_install(self, b):
        item = b.get("item") or {}
        target = agent_install_path(b.get("target", ""))
        if not target:
            return self.fail("目标智能体不存在", 404)
        root = download_market(item)
        name = item.get("name") or root.name
        folder = safe_folder_name(b.get("name") or item.get("slug") or name)
        dst = install_skill_dir(root, target, folder, bool(b.get("force")))
        scan_skills(True)
        log_action("market", f"从 {item.get('source','网络')} 安装了「{name}」")
        return self.ok({"message": f"「{name}」已安装", "path": str(dst)})

    def api_mkdir(self, b):
        target = agent_install_path(b.get("agent", ""))
        if not target:
            return self.fail("智能体不存在", 404)
        # 只允许在用户主目录或已配置的盘符下创建，避免误建到系统目录
        target.mkdir(parents=True, exist_ok=True)
        scan_skills(True)
        log_action("config", f"已创建 Skill 目录：{target}")
        return self.ok({"message": "目录已创建", "path": str(target)})

    def api_agents(self, b):
        agents = b.get("agents")
        if not isinstance(agents, list):
            return self.fail("参数错误", 400)
        save_agents(agents)
        AGENT_CACHE["agents"] = agents
        scan_skills(True)
        log_action("config", "智能体适配器配置已更新")
        return self.ok({"message": "配置已保存"})

    def api_open(self, b):
        s, path = resolve_key(b.get("key", ""))
        p = path if s else expand(b.get("path", ""))
        if not p or not Path(p).exists():
            return self.fail("路径不存在", 404)
        try:
            if sys.platform == "win32":
                os.startfile(str(p))  # noqa
            elif sys.platform == "darwin":
                os.system(f'open "{p}"')
            else:
                os.system(f'xdg-open "{p}"')
        except Exception as e:
            return self.fail(f"打开失败：{e}")
        return self.ok({})


def discover_local():
    """扫描主目录下疑似 Skill 目录，列出尚未被任何适配器接管的路径。"""
    known = set()
    for ag in get_agents():
        for p in ag.get("paths", []):
            known.add(str(expand(p).resolve()).lower())
    found = []
    skip = {"node_modules", ".git", "__pycache__", "AppData", "cache", "Cache", "Temp"}
    for base in [HOME]:
        try:
            entries = list(os.scandir(base))
        except OSError:
            continue
        for e in entries:
            if not e.is_dir(follow_symlinks=False):
                continue
            if e.name in skip and not e.name.startswith("."):
                continue
            try:
                subs = list(os.scandir(e.path))
            except OSError:
                continue
            for sub in subs:
                if not sub.is_dir(follow_symlinks=False):
                    continue
                if "skill" not in sub.name.lower():
                    continue
                sp = Path(sub.path).resolve()
                if str(sp).lower() in known:
                    continue
                n = len(find_skill_files(sp, 2))
                if n >= 1:
                    found.append({"path": str(sp), "count": n, "parent": e.name})
    return sorted(found, key=lambda x: -x["count"])[:30]


def stop_running_service():
    """给无控制台窗口的 exe 提供退出入口：向已运行实例发送 /api/quit。"""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ports = []
    try:
        ports.append(int((DATA / "port.txt").read_text(encoding="utf-8").strip()))
    except Exception:
        pass
    ports += list(range(8765, 8780))
    seen = set()
    for p in ports:
        if p in seen:
            continue
        seen.add(p)
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/api/quit" % p, data=b"{}",
                                         headers={"Content-Type": "application/json"}, method="POST")
            with opener.open(req, timeout=1.2) as r:
                r.read()
            return True
        except Exception:
            continue
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--version", action="store_true", help="打印版本号后退出")
    ap.add_argument("--stop", action="store_true", help="停止已运行的 SkillDock 服务")
    args = ap.parse_args()
    if args.version:
        print("%s %s (build %s)" % (APP_NAME, APP_VERSION, BUILD_DATE))
        return
    if args.stop:
        stop_running_service()
        return
    # "启动自动扫描"开关：关闭时加载上次的磁盘缓存，不再重新遍历技能目录；
    # 开启（默认）或没有缓存时，仍执行强制全量扫描。手动刷新始终走 /api/scan 强制扫描。
    settings = read_json(SETTINGS_FILE, {})
    auto_scan = settings.get("autoScan", True) is not False
    cached = load_skill_cache()
    if auto_scan or not cached:
        scan_skills(True)
    else:
        SKILL_INDEX["items"] = cached
        SKILL_INDEX["ts"] = time.time()
        print("  已加载上次扫描缓存 %d 个 Skill（启动自动扫描已关闭）" % len(cached))
    port = args.port
    for attempt in range(12):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1
    else:
        print("找不到可用端口"); return
    url = f"http://127.0.0.1:{port}/"
    try:
        (DATA / "port.txt").write_text(str(port), encoding="utf-8")
    except Exception:
        pass
    print("=" * 60)
    print("  %s %s  本地 Skill 控制台已启动" % (APP_NAME, APP_VERSION))
    print(f"  打开: {url}")
    print(f"  安装目录: {APP_HOME}")
    print(f"  下载目录: {DOWNLOADS}")
    print(f"  已扫描 {len(SKILL_INDEX['items'])} 个 Skill")
    print("  按 Ctrl+C 停止")
    print("=" * 60)
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
        srv.shutdown()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # 无控制台窗口的 exe 也要留下可排查的痕迹
        try:
            (DATA / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
        except Exception:
            pass
        raise
