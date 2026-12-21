# -*- coding: utf-8 -*-
"""生成 static/i18n.js：英文手工精译 + 繁体由 opencc 自动派生。

键是界面上的简体中文原文，值是对应译文。运行时 t() 先做整串精确匹配，
再做短语替换，从而覆盖 app.js 动态拼接的中文（如「共配置 12 个」）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / "_build" / "deps"
if DEPS.exists():
    sys.path.insert(0, str(DEPS))

# ---------------------------------------------------------------- 英文精译
# 分类名（后端固定分类）
EN = {
    # ---- 分类 ----
    "视频与影像": "Video & Film", "金融与投资": "Finance & Investing",
    "内容创作": "Content Creation", "电商与营销": "E-commerce & Marketing",
    "设计与视觉": "Design & Visual", "办公与文档": "Office & Docs",
    "开发与工程": "Development", "数据与 AI": "Data & AI",
    "系统与效率": "System & Productivity", "其他": "Other",

    # ---- 导航 / 全局 ----
    "总览": "Overview", "技能库": "Library", "智能体": "Agents",
    "发现": "Discover", "设置": "Settings",
    "快速投递区 · 拖技能到这里": "Quick Drop · Drag skills here",
    "本地服务已连接": "Local service connected",
    "扫描": "scan", "重新扫描": "Rescan", "切换深浅色": "Toggle theme",
    "搜索本地 Skill，回车进入技能库…": "Search local skills, press Enter for Library…",
    "搜索名称、介绍、作者…": "Search name, description, author…",
    "试试：PDF、Excel、前端设计、视频剪辑…": "Try: PDF, Excel, UI design, video editing…",

    # ---- 侧栏 / 顶部 ----
    "SKILL CONTROL CENTER": "SKILL CONTROL CENTER",
    "你的 Skills，": "Your Skills,", "一处掌控": "all in one place",
    "把分散在各智能体里的技能，统一查看、分类、推送和安装。":
        "View, organize, push and install skills scattered across your AI agents — all in one place.",
    "浏览技能库": "Browse Library", "发现新技能": "Discover Skills",
    "个已收录技能": "skills indexed", "来自": "from",
    "个已接入的智能体": "connected agents",
    "技能分类分布": "Category Distribution", "类": "categories", "总计": "Total",
    "已接入智能体": "Connected Agents", "管理": "Manage",
    "实时读取本机目录 · 点击徽章可筛选该智能体的技能":
        "Reading local directories live · click a badge to filter that agent's skills",
    "技能总数": "Total Skills", "全部来源": "all sources",
    "接入智能体": "Agents Connected", "文件总数": "Total Files",
    "最近操作": "Recent Activity", "最近更新的技能": "Recently Updated",
    "全部": "All",
    "把技能「拖」给另一个智能体": "Drag a skill to another agent",
    "在技能库里按住任意卡片，拖到左侧的智能体投递区，即可完成跨端推送，无需手动复制目录。":
        "In Library, hold any card and drop it onto an agent on the left to push across — no manual folder copying.",
    "试试看": "Try it",

    # ---- 总览卡片 ----
    "共配置": "configured", "个": "", "技能最多的分类": "top category",
    "已接入来源": "sources connected", "平均文件数": "avg. files",
    "每个 Skill": "per skill", "暂无操作记录，试着推送或安装一个技能吧":
        "No activity yet — try pushing or installing a skill",
    "暂无数据": "No data",

    # ---- 技能库 ----
    "所有本地与智能体上的 Skill，按分类整理，支持搜索、详情、推送与卸载。":
        "All local and agent skills, organized by category, with search, details, push and remove.",
    "从本地安装": "Install from Local", "从网络安装": "Install from Web",
    "全部智能体": "All agents", "按名称": "By name", "按更新时间": "By modified",
    "按智能体": "By agent", "按分类": "By category",
    "合并同名": "Merge duplicates",
    "同名技能可能装在多个智能体上，合并后只显示一条":
        "Same-named skills may exist on several agents; merged view shows one entry",
    "重置筛选": "Reset filters",
    "贴士": "Tip",
    "拖动技能卡片到左侧的": "Drag a skill card to the ",
    "智能体投递区": "agent drop zone",
    "即可跨端推送，点击卡片可查看完整介绍。": "to push across; click a card for full details.",
    "没有找到匹配的技能": "No matching skills",
    "换个关键词，或重置筛选条件试试。": "Try another keyword or reset the filters.",
    "只读": "Read-only", "详情": "Details", "推送": "Push", "目录": "Folder",
    "移除": "Remove", "文件": "files",
    "已在": "installed on", "个智能体上安装": "agents",

    # ---- 详情抽屉 ----
    "正在读取 SKILL.md…": "Loading SKILL.md…",
    "内置 / 只读": "Built-in / Read-only",
    "功能介绍": "Description", "基本信息": "Details",
    "所在路径": "Path", "来源智能体": "Source agent",
    "文件 / 体积": "Files / Size", "最近更新": "Last updated",
    "作者": "Author", "允许工具": "Allowed tools",
    "包含文件": "Included files", "SKILL.md 原文": "SKILL.md source",
    "个文件": " files",
    "推送到其他智能体": "Push to another agent", "打开目录": "Open folder",

    # ---- 推送 / 删除 / 安装 ----
    "确认": "Confirm", "取消": "Cancel", "关闭": "Close",
    "已推送到": "Pushed to",
    "目标已存在同名 Skill": "A skill with this name already exists",
    "覆盖会用源目录完整替换目标目录，原内容将丢失。":
        "Overwriting fully replaces the target folder; existing content will be lost.",
    "建议先确认两个版本是否一致，或改用「详情」查看内容后再决定。":
        "Check whether the two versions match, or use Details to inspect before deciding.",
    "仍然覆盖": "Overwrite anyway",
    "推送 Skill": "Push Skill",
    "完整复制到另一个智能体，源文件保持不变。":
        "is copied to another agent; the source stays unchanged.",
    "来源": "Source", "目标智能体": "Target agent",
    "开始推送": "Start push", "请选择目标智能体": "Please choose a target agent",
    "移除这个 Skill？": "Remove this Skill?", "来自": "from",
    "不会永久删除：目录会移动到 SkillDock 的本地回收站，随时可在「设置 → 回收站」里恢复。":
        "Not permanent: the folder moves to SkillDock's local Recycle Bin and can be restored in Settings → Recycle Bin.",
    "移入回收站": "Move to Recycle Bin", "已移入回收站": "Moved to Recycle Bin",
    "选择一个含 SKILL.md 的文件夹、本地 ZIP，或远程 ZIP 链接。":
        "Choose a folder with SKILL.md, a local ZIP, or a remote ZIP URL.",
    "来源类型": "Source type", "本地文件夹": "Local folder",
    "本地 ZIP 包": "Local ZIP", "远程 ZIP 链接": "Remote ZIP URL",
    "路径 / 链接": "Path / URL", "安装后的目录名（可选）": "Install folder name (optional)",
    "留空则自动推断": "Leave blank to auto-detect",
    "安装到": "Install to", "安装": "Install", "请填写路径": "Please enter a path",
    "请填写路径或链接": "Please enter a path or URL",
    "安装完成，已更新技能库": "Installed and Library refreshed",
    "是否覆盖现有目录？": "Overwrite the existing folder?",
    "覆盖会删除目标目录的原有内容。": "Overwriting deletes the target folder's current content.",
    "覆盖安装": "Overwrite & install", "覆盖安装完成": "Overwrite install complete",
    "已安装": "Installed",

    # ---- 智能体管理 ----
    "智能体接入": "Agent Adapters",
    "每个智能体对应一组本地 Skill 目录。路径可以修改，未创建的目录可一键新建。":
        "Each agent maps to a set of local Skill folders. Edit paths or create missing folders in one click.",
    "扫描未接管的目录": "Scan unmanaged folders", "保存配置": "Save config",
    "本机主要智能体": "Primary agents", "其他来源": "Other sources",
    "目录已就绪": "Folder ready", "目录尚未创建 / 未检测到": "Folder missing / not detected",
    "尚未创建 / 未检测": "Missing / not detected",
    "一键创建": "Create now", "设为默认": "Set default", "默认目标": "Default target",
    "默认安装目标已设为": "Default install target set to",
    "目录已创建，现在可以推送技能到这里了": "Folder created — you can now push skills here",
    "适配器配置已保存并重新扫描": "Adapters saved and rescanned",
    "前往智能体页面管理": "Manage on the Agents page",
    "暂无已接入的智能体": "No agents connected",
    "正在扫描主目录…": "Scanning home directory…",
    "个尚未接管的 Skill 目录": "unmanaged Skill folders",
    "接入到…": "Attach to…", "把目录接入到智能体": "Attach folder to an agent",
    "追加到哪个适配器": "Append to adapter", "接入": "Attach",
    "该路径已在配置中": "This path is already configured",
    "已接入，正在重新扫描": "Attached, rescanning",
    "没有发现新的目录，当前配置已覆盖本机主要来源。":
        "No new folders found; current config already covers the main local sources.",

    # ---- 发现 / 市场 ----
    "DISCOVER & INSTALL": "DISCOVER & INSTALL",
    "找到下一个": "Find your next", "好用的 Skill": "great Skill",
    "搜索 SkillHub 社区与 GitHub 资源，一键下载并安装到指定的智能体。":
        "Search SkillHub and GitHub, then download and install to any agent in one click.",
    "搜索": "Search", "SkillHub 社区": "SkillHub Community",
    "GitHub 仓库": "GitHub Repos", "精选资源": "Featured",
    "安装到": "Install to",
    "下载后会自动解压、校验并安装到该目录": "Downloads are verified and installed into this folder",
    "正在检索": "Searching", "网络不可用": "Network unavailable",
    "已切换到离线精选资源": "— switched to offline featured resources",
    "找到": "Found", "个结果": "results", "GitHub 公开仓库": "GitHub public repos",
    "SkillHub 社区": "SkillHub community",
    "暂无介绍": "No description",
    "下载": "downloads", "一键安装": "Install now", "下载中…": "Downloading…",
    "没有搜到相关资源": "No resources found",
    "换个关键词，或切换到另一个来源试试。": "Try another keyword or source.",
    "Anthropic 官方 Skills": "Anthropic Official Skills",
    "官方示例技能集合：文档处理、PDF、前端设计、MCP 构建等，适合作为编写自己 Skill 的模板参考。":
        "Official example skills: docs, PDF, front-end, MCP building — great templates for your own skills.",
    "官方": "Official",
    "社区维护的 Claude Skills 精选清单，按场景分类，适合按图索骥找灵感。":
        "Community-curated Claude Skills list by scenario — a good source of inspiration.",
    "精选": "Featured",
    "从本地文件 / 链接安装": "Install from file / URL",
    "完整路径，例如 D:\\AI\\skills\\my-skill 或 https://…/skill.zip":
        "Full path, e.g. D:\\AI\\skills\\my-skill or https://…/skill.zip",
    "安装名（可选）": "Install name (optional)",
    "目录或压缩包内需包含 SKILL.md；安装前会做路径安全校验，同名技能会先询问是否覆盖。":
        "The folder or archive must contain SKILL.md. Paths are validated; name conflicts ask before overwrite.",

    # ---- 设置 ----
    "设置与回收站": "Settings & Recycle Bin",
    "主题、默认安装目标、已移除技能的恢复，以及完整操作日志。":
        "Theme, default install target, restore removed skills, and full activity log.",
    "桌面软件设置": "Desktop Preferences",
    "开机自动启动": "Launch at startup", "登录 Windows 后自动运行 SkillDock":
        "Run SkillDock automatically after Windows sign-in",
    "关闭时缩到托盘": "Minimize to tray on close",
    "点关闭按钮隐藏到托盘而非退出": "Hide to tray instead of quitting when you close",
    "启动时最小化": "Start minimized", "启动后直接缩到系统托盘":
        "Start directly in the system tray",
    "启动自动扫描": "Scan on startup",
    "关闭后启动仅加载上次结果，更快打开": "When off, load cached results for a faster start",
    "界面动效": "Animations", "入场、悬停、页面切换动画":
        "Entrance, hover and page transition effects",
    "启动时检查更新": "Check updates on startup",
    "联网核对是否有新版本": "Check GitHub for a newer version online",
    "技能索引": "Skill index",
    "下次启动时扫描 · 也可随时手动刷新": "Scans next launch · or refresh manually anytime",
    "已关闭自动扫描，启动仅加载上次结果 · 可随时手动刷新":
        "Auto scan off, loads cached results · refresh manually anytime",
    "立即刷新技能": "Refresh skills now",
    "安装目录": "Install folder", "下载目录": "Downloads folder",
    "打开": "Open", "更改": "Change",
    "重启软件": "Restart app", "退出软件": "Quit app", "设置自动保存": "Settings save automatically",
    "接入的智能体": "Connected agents", "管理全部": "Manage all",
    "这里显示本机已接入的智能体及其 Skill 目录状态。新增、修改路径或设为默认目标，请到「智能体」页面管理。":
        "Shows connected agents and their folder status. To add, edit paths or set defaults, use the Agents page.",
    "外观偏好": "Appearance", "界面主题": "Theme",
    "浅色柔和渐变 / 深色科幻": "Light gradient / dark sci-fi",
    "浅色": "Light", "深色": "Dark", "动效": "Animations",
    "默认安装目标": "Default install target",
    "从网络安装时的默认落点": "Default destination for web installs",
    "语言": "Language", "界面显示语言": "Interface language",
    "跟随系统": "Follow system",
    "安全说明": "Safety",
    "删除操作一律移入本地回收站，可随时恢复": "Deletes go to a local Recycle Bin and can be restored",
    "内置 / 只读目录禁止删除，只能向外推送": "Built-in / read-only folders cannot be deleted, only pushed from",
    "所有写入路径都校验在已配置目录内": "All write paths are validated against configured folders",
    "解压 ZIP 时校验路径遍历，拒绝非法成员": "ZIP extraction blocks path traversal and unsafe members",
    "服务仅监听 127.0.0.1，不对外暴露": "Service listens on 127.0.0.1 only, never exposed publicly",
    "回收站": "Recycle Bin", "项": "items", "恢复": "Restore", "永久删除": "Delete forever",
    "回收站是空的 · 被移除的技能会先放到这里": "Recycle Bin is empty · removed skills land here first",
    "已恢复到原位置": "Restored to original location",
    "永久删除这个备份？": "Delete this backup permanently?",
    "此操作不可撤销。": "This cannot be undone.",
    "备份目录将从磁盘上彻底删除。": "The backup folder will be permanently removed from disk.",
    "已永久删除": "Permanently deleted",
    "操作日志": "Activity Log", "刷新": "Refresh", "暂无操作日志": "No activity yet",
    "安装信息与下载目录": "Installation & Downloads",
    "LOGO": "LOGO", "软件版本": "Version",
    "源码运行": "source", "EXE 安装版": "Desktop build", "macOS 桌面版": "macOS Desktop",
    "最新版本": "Latest version",
    "检查更新": "Check for updates", "前往下载": "Go to download",
    "发现新版本，点击下方前往下载": "New version available — click below to download",
    "已是最新版本": "You're up to date", "暂无发布信息": "No release info",
    "检查中…": "Checking…", "更新检查完成": "Update check complete",
    "自定义下载目录（绝对路径），留空保持当前设置": "Custom downloads folder (absolute path); blank keeps current",
    "更改下载目录": "Change downloads folder",
    "退出本地服务": "Stop local service",
    "已留存": "kept", "个下载包": "downloads",
    "从网络安装的技能包会留存在此目录": "Packages installed from the web are kept here",
    "请填写新的下载目录绝对路径": "Please enter an absolute path for the downloads folder",
    "下载目录已更新": "Downloads folder updated", "下载目录已更改": "Downloads folder changed",
    "退出 SkillDock": "Quit SkillDock",
    "软件窗口将关闭，本地服务同步停止。": "The window closes and the local service stops.",
    "本地服务将停止，关闭本页面即可。下次从桌面图标重新启动。":
        "The local service stops; close this page. Restart from the desktop icon next time.",
    "确认退出": "Confirm quit", "本地服务已停止": "Local service stopped",
    "保存当前状态并重新启动 SkillDock。": "Save current state and restart SkillDock.",
    "立即重启": "Restart now",
    "本地服务将停止，软件窗口将关闭。": "The local service stops and the app window closes.",
    "设置已保存": "Settings saved", "保存失败：": "Save failed: ",
    "刷新失败：": "Refresh failed: ",
    "已重新扫描本机技能": "Rescanned local skills",
    "已重新扫描本机目录": "Rescanned local folders",
    "默认安装目标已更新": "Default install target updated",

    # ---- 抽屉底部 / 拖拽 ----
    "松手即可推送到": "Release to push to",
    "无法连接本地服务，请确认 server.py 正在运行": "Cannot reach local service — is server.py running?",
    "请求失败": "Request failed",

    # ---- 快捷搜索词 ----
    "PDF 处理": "PDF processing", "Excel 表格": "Excel sheets", "前端设计": "UI design",
    "视频剪辑": "Video editing", "数据分析": "Data analysis", "PPT 生成": "PPT generation",
    "网页抓取": "Web scraping", "自动写作": "Auto writing",

    # ---- 关于 ----
    "本地 Skill 控制台 · 零依赖 Python 标准库后端 + 原生前端 · 数据全部留在本机":
        "Local Skill Console · zero-dependency Python stdlib backend + native frontend · all data stays on your machine",
    "由": "by", "设计": "design",

    # ---- 安装向导 / 其它 ----
    "沐风": "Mufeng", "沐风Design": "Mufeng Design",
    "由 沐风Design 设计": "Designed by Mufeng Design",
}

# ---------------------------------------------------------------- 繁体（opencc 派生）
try:
    import opencc
    _cc = opencc.OpenCC("s2t")
    TW = {k: _cc.convert(k) for k in EN}
except Exception as exc:  # 无 opencc 时退化为原文（界面仍可读）
    print(f"[warn] opencc unavailable ({exc}); zh-TW falls back to source text", file=sys.stderr)
    TW = {k: k for k in EN}

# ---------------------------------------------------------------- 输出 JS
def js(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)

OUT = ROOT / "static" / "i18n.js"
out = f'''/* ============================================================
   SkillDock i18n — 简体中文 / English / 繁體中文
   由 _build/gen_i18n.py 生成，请勿手改（改词条请改脚本后重跑）
   ============================================================ */
(() => {{
'use strict';

const DICT = {{
  'zh-CN': {{}},
  en: {js(EN)},
  'zh-TW': {js(TW)},
}};

const I = {{
  lang: 'zh-CN',
  ready: false,
  _listeners: [],

  detect() {{
    const saved = localStorage.getItem('sd-lang');
    if (saved && DICT[saved]) return saved;
    // 首次启动：英文系统优先英文，中文系统跟随简繁
    const nav = (navigator.language || '').toLowerCase();
    if (nav.startsWith('zh')) return nav.includes('tw') || nav.includes('hk') ? 'zh-TW' : 'zh-CN';
    return 'en';
  }},

  t(s) {{
    if (s == null) return s;
    const text = String(s);
    if (!DICT[this.lang] || this.lang === 'zh-CN') return text;
    const d = DICT[this.lang];
    if (d[text] !== undefined) return d[text];           // 整串精确匹配
    // 短语替换：长键优先，避免短键先命中
    let out = text;
    for (const k of I._keys) {{
      if (out.includes(k)) out = out.split(k).join(d[k]);
    }}
    return out;
  }},

  setLang(lang, persist = true) {{
    if (!DICT[lang]) lang = 'zh-CN';
    this.lang = lang;
    document.documentElement.lang = lang === 'zh-TW' ? 'zh-Hant'
      : lang === 'zh-CN' ? 'zh-CN' : 'en';
    if (persist) {{
      localStorage.setItem('sd-lang', lang);
      // 与后端设置同步（不覆盖主题/默认目标）
      try {{
        const cfg = window.sdSettings || {{}};
        fetch('/api/settings', {{
          method: 'POST', headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{data: {{lang, theme: cfg.theme || document.documentElement.dataset.theme || 'light',
                                         defaultAgent: cfg.defaultAgent || 'workbuddy'}}}})
        }}).catch(() => {{}});
      }} catch (e) {{}}
    }}
    document.querySelectorAll('[data-lang-active]').forEach(el => {{
      el.classList.toggle('active', el.dataset.langActive === lang);
    }});
    this.apply(document);
    this._listeners.forEach(fn => {{ try {{ fn(lang); }} catch (e) {{}} }});
    if (window.sdLangChanged) window.sdLangChanged(lang);
  }},

  onChange(fn) {{ this._listeners.push(fn); }},

  apply(root) {{
    if (!root || root.nodeType === 9) root = document.body;
    if (!root) return;
    const skip = new Set(['SCRIPT', 'STYLE', 'SVG', 'PATH', 'CODE']);
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let n;
    while ((n = walk.nextNode())) {{
      if (n.parentElement && skip.has(n.parentElement.tagName)) continue;
      if (!n.nodeValue || !n.nodeValue.trim()) continue;
      nodes.push(n);
    }}
    for (const node of nodes) {{
      if (!node._sdOrig) node._sdOrig = node.nodeValue;
      node.nodeValue = this.t(node._sdOrig);
    }}
    // 属性型文本
    const attrs = ['placeholder', 'title', 'aria-label'];
    const els = [root].concat(Array.from(root.querySelectorAll ? root.querySelectorAll('*') : []));
    for (const el of els) {{
      if (!el || !el.dataset) continue;
      for (const a of attrs) {{
        if (el.hasAttribute(a)) {{
          const key = '_sdOrig_' + a;
          if (el[key] === undefined) el[key] = el.getAttribute(a);
          const v = this.t(el[key]);
          if (v !== el.getAttribute(a)) el.setAttribute(a, v);
        }}
      }}
    }}
  }},

  observe() {{
    const mo = new MutationObserver(muts => {{
      if (this._applying) return;
      this._applying = true;
      for (const m of muts) {{
        if (m.type === 'childList') {{
          for (const node of m.addedNodes) {{
            if (node.nodeType === 1) this.apply(node);
            else if (node.nodeType === 3 && node.nodeValue && node.nodeValue.trim()) {{
              if (!node._sdOrig) node._sdOrig = node.nodeValue;
              node.nodeValue = this.t(node._sdOrig);
            }}
          }}
        }}
      }}
      this._applying = false;
    }});
    mo.observe(document.body, {{childList: true, subtree: true}});
    this._mo = mo;
  }},
}};

// 按长度降序，保证长短语优先匹配
I._keys = Object.keys(DICT.en).sort((a, b) => b.length - a.length);

window.SD_I18N = I;
I.lang = I.detect();
document.documentElement.lang = I.lang === 'zh-TW' ? 'zh-Hant' : I.lang === 'zh-CN' ? 'zh-CN' : 'en';
I.ready = true;
}})();
'''
OUT.write_text(out, encoding="utf-8")
print(f"generated {OUT}  ({OUT.stat().st_size // 1024} KB, {len(EN)} entries)")
