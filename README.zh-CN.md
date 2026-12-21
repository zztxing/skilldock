# SkillDock · 本地 Skill 控制台

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md)

> 一个跑在本机的 AI 智能体技能（Skill）管理软件。把分散在各个智能体里的技能目录统一接进一个界面：查看、分类、推送、卸载，以及从网络搜索并一键安装。
>
> **支持 Windows 10/11 64 位与 macOS 12+ Apple Silicon（M1/M2/M3/M4）**。两个平台均为自包含原生应用，无需 Python、Node.js 或浏览器；离线可用，不联网上传任何本地数据。界面支持简体中文 / English / 繁體中文（设置里随时切换）。
>
> ✦ 由 **沐风Design** 设计

![SkillDock](assets/SkillDock-S-Transparent-source.png)

---

## 界面一览

<p align="center">
  <img src="docs/screenshots/01-overview.png" alt="总览" width="720">
</p>

一屏掌握全部技能：渐变数字卡、分类环形图、已接入智能体、快捷投递区。

## ⭐ 核心亮点：拖拽式跨智能体推送

**像拖文件一样，把技能从一个智能体「拖」到另一个智能体**——这是 SkillDock 最省事的功能。按住任意技能卡片，拖到左侧目标智能体图标上，目标项会高亮并提示「松手即可推送」，松手即完成复制。源技能不变，同名冲突会先确认。

<p align="center">
  <img src="docs/screenshots/03-drag-hover.png" alt="拖拽推送" width="720">
</p>

更多功能与完整图文教学（技能库、推送弹窗、详情抽屉、设置、深色模式）见 **[使用指南](docs/使用指南.md)**。

---

## 下载安装（推荐）

到 [Releases 页面](../../releases/latest) 下载最新版，选择其一：

| 文件 | 平台 | 说明 |
|---|---|---|
| `SkillDock-Desktop-vX.Y.Z-Setup.exe` | Windows 10/11 64 位 | **独立桌面软件**，双击安装，带原生窗口（推荐） |
| `SkillDock-Desktop-vX.Y.Z-Portable.exe` | Windows 10/11 64 位 | 免安装单文件 exe，双击即用 |
| `SkillDock-Browser-vX.Y.Z-Setup.exe` | Windows 10/11 64 位 | 浏览器版安装向导（用系统浏览器打开界面） |
| `SkillDock-vX.Y.Z-macOS-arm64.zip` | macOS 12+ Apple Silicon | **原生 Mac 应用**（M1/M2/M3/M4），自包含 `.app` |

- 两个平台都**不需要 Python、不需要 Node.js、不需要联网**。
- 每个版本都有独立 Release，历史版本可回退下载。
- 校验：每个 Release 附 `SHA256.txt`，Windows 用 `certutil -hashfile <文件> SHA256`，macOS 用 `shasum -a 256 <文件>`。

### macOS 安装（Apple Silicon）

1. 下载 `SkillDock-2.6.0-macOS-arm64.zip` 并解压。
2. 把 `SkillDock.app` 拖进「应用程序」（也可下载 Release 里的 `install-macOS.command` 双击自动下载并安装）。
3. 首次打开若提示「来自身份不明的开发者」：按住 **Control 点击 `SkillDock.app` → 打开**，或终端执行 `xattr -cr /Applications/SkillDock.app`。未签名开源应用属正常提示。

macOS 版内置零依赖 Node.js 后端，原生菜单栏、托盘图标、登录项自启，数据存于 `~/Library/Application Support/SkillDock/`。

详细的 macOS 安装教学（ Gatekeeper 放行、校验、数据位置、常见问题）见 **[v2.6.0 发布说明与 macOS 安装教程](docs/发布说明-v2.6.0.md)**（English: [Release Notes & macOS Guide](docs/RELEASE-NOTES-v2.6.0.md)）。

## 检查更新

软件内置更新入口：**设置 → 安装信息与下载目录 → 检查更新**。
点击后会向本仓库的 GitHub Releases API 查询最新版本：

- 有新版本：显示「发现新版本」并给出「前往下载」按钮（打开最新 Release 页）。
- 已是最新：显示「已是最新版本」。
- 离线 / 网络异常：显示可读的错误提示，不影响软件正常使用。

桌面版设置里还有「启动时检查更新」开关（默认开启）。

---

## 从源码运行

需要 Python 3.9+（已在 3.13 验证）：

```bash
git clone https://github.com/zztxing/skilldock.git
cd skilldock
python server.py                # 默认端口 8765，自动打开浏览器
python server.py --port 9000    # 指定端口
python server.py --no-browser   # 不自动开浏览器
```

浏览器打开 `http://127.0.0.1:8765/`。服务只监听 `127.0.0.1`，不对外暴露。按 `Ctrl+C` 停止；端口被占用会自动顺延。

## 从源码构建 exe

构建依赖已放在 `_build/deps`（不污染系统 Python）。**每次发布前先递增版本号**：

```bash
python _build/bump_version.py            # 补丁号 +1；也支持 minor/major/X.Y.Z
python _build/make_logo.py               # 生成 Logo 与版本资源（需 Pillow）
python _build/build.py                   # 浏览器版：主程序 + 安装向导（需 PyInstaller）
python _build/package.py                 # 组装浏览器版发行包
cd _build/desktop && python build_all.py # 桌面版：后端 + 便携版 + 安装版（需 Electron）
python package_desktop.py                # 组装桌面版发行包
```

版本号唯一数据源是根目录 `VERSION.json`，其余脚本、前端、exe 属性、发行包命名全部自动同步。

---

## 核心功能

### 查看
- 扫描所有已配置智能体的 Skill 目录，解析 `SKILL.md` frontmatter（`name` / `description` / `category` / `version` / `author` 等）。
- 自动归类到 10 个中文分类；总览页有分类环形图、智能体接入条、统计卡与最近操作。
- 技能库支持按分类 / 智能体 / 关键词筛选与四种排序；点卡片看详情、文件清单与 `SKILL.md` 原文。

### 管理
- **推送**：把 Skill 复制到另一个智能体目录，或把卡片拖到左侧投递区。
- **移除**：移到回收站（`data/backup/`），可恢复或永久删除；只读目录禁止删除。
- **安装**：本地文件夹、本地 ZIP、远程 ZIP 链接；自动定位含 `SKILL.md` 的根目录，校验 ZIP 路径遍历。
- **智能体配置**：修改适配器路径、设默认目标、创建缺失目录、扫描未接管目录。

### 查找
- 对接 SkillHub 公开接口搜索 / 下载技能。
- GitHub 仓库搜索，一键下载安装。
- 网络不可用时降级到内置精选资源；也支持直接粘贴远程 ZIP 链接。

---

## 目录结构

```
SkillDock/
├── server.py            # 本地服务：扫描/解析/管理/网络源，全部标准库
├── agents.json          # 智能体适配器配置
├── start.bat            # 一键启动
├── VERSION.json         # 版本号唯一数据源
├── logo.ico / logo.png  # 品牌图标（沐风Design）
├── assets/              # Logo 源件 ICO / PNG / SVG
├── static/
│   ├── index.html / app.css / app.js / favicon.svg
│   └── icons/           # 各智能体官方图标
├── _build/              # exe 构建脚本
└── data/                # 运行时数据（自动生成，不入仓库）
```

## 适配器怎么加

编辑 `agents.json` 的 `agents` 数组，或在界面「智能体」页改路径。字段：

| 字段 | 说明 |
|---|---|
| `id` | 唯一标识 |
| `name` / `badge` / `color` / `color2` | 显示名、徽章字母、渐变色 |
| `icon` | 图标路径（`/icons/xxx.svg`） |
| `featured` | 是否显示在总览的智能体横条 |
| `paths` | 要扫描的 skill 根目录列表，支持 `~` 开头 |
| `install_to` | 安装 / 推送的默认落点 |
| `readonly_paths` | 只读目录：可查看、可向外推送，但禁止删除 |

---

## 安全与隐私

- 服务只监听 `127.0.0.1`，不对外暴露；路径穿越有校验。
- 本地技能数据、配置、日志全部留在本机，不上传。
- 唯一联网场景：搜索 / 安装网络技能、检查 GitHub 更新（仅读取 Release 信息）。

## 许可证

MIT License，详见 [LICENSE](LICENSE)。
