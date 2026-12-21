# SkillDock · 本地 Skill 控制檯

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文**

> 一個跑在本機的 AI 智能體技能（Skill）管理軟件。把分散在各個智能體裏的技能目錄統一接進一個界面：查看、分類、推送、卸載，以及從網絡搜索並一鍵安裝。
>
> **支援 Windows 10/11 64 位與 macOS 12+ Apple Silicon（M1/M2/M3/M4）**。兩個平臺均爲自包含原生應用，無需 Python、Node.js 或瀏覽器；離線可用，不聯網上傳任何本地數據。界面支援簡體中文 / English / 繁體中文（設置裏隨時切換）。
>
> ✦ 由 **沐風Design** 設計

![SkillDock](assets/SkillDock-S-Transparent-source.png)

---

## 界面一覽

<p align="center">
  <img src="docs/screenshots/01-overview.png" alt="總覽" width="720">
</p>

一屏掌握全部技能：漸變數字卡、分類環形圖、已接入智能體、快捷投遞區。

## ⭐ 核心亮點：拖拽式跨智能體推送

**像拖文件一樣，把技能從一個智能體「拖」到另一個智能體**——這是 SkillDock 最省事的功能。按住任意技能卡片，拖到左側目標智能體圖標上，目標項會高亮並提示「鬆手即可推送」，鬆手即完成複製。源技能不變，同名衝突會先確認。

<p align="center">
  <img src="docs/screenshots/03-drag-hover.png" alt="拖拽推送" width="720">
</p>

更多功能與完整圖文教學（技能庫、推送彈窗、詳情抽屜、設置、深色模式）見 **[使用指南](docs/使用指南.md)**。

---

## 下載安裝（推薦）

到 [Releases 頁面](../../releases/latest) 下載最新版，選擇其一：

| 文件 | 平臺 | 說明 |
|---|---|---|
| `SkillDock-Desktop-vX.Y.Z-Setup.exe` | Windows 10/11 64 位 | **獨立桌面軟件**，雙擊安裝，帶原生窗口（推薦） |
| `SkillDock-Desktop-vX.Y.Z-Portable.exe` | Windows 10/11 64 位 | 免安裝單文件 exe，雙擊即用 |
| `SkillDock-Browser-vX.Y.Z-Setup.exe` | Windows 10/11 64 位 | 瀏覽器版安裝嚮導（用系統瀏覽器打開界面） |
| `SkillDock-vX.Y.Z-macOS-arm64.zip` | macOS 12+ Apple Silicon | **原生 Mac 應用**（M1/M2/M3/M4），自包含 `.app` |

- 兩個平臺都**不需要 Python、不需要 Node.js、不需要聯網**。
- 每個版本都有獨立 Release，歷史版本可回退下載。
- 校驗：每個 Release 附 `SHA256.txt`，Windows 用 `certutil -hashfile <文件> SHA256`，macOS 用 `shasum -a 256 <文件>`。

### macOS 安裝（Apple Silicon）

1. 下載 `SkillDock-2.6.0-macOS-arm64.zip` 並解壓。
2. 把 `SkillDock.app` 拖進「应用程序」（也可下載 Release 裏的 `install-macOS.command` 雙擊自動下載並安裝）。
3. 首次打開若提示「來自身份不明的開發者」：按住 **Control 點擊 `SkillDock.app` → 打開**，或終端執行 `xattr -cr /Applications/SkillDock.app`。未簽名開源應用屬正常提示。

macOS 版內置零依賴 Node.js 後端，原生選單欄、託盤圖標、登錄項自啓，數據存於 `~/Library/Application Support/SkillDock/`。

詳細的 macOS 安裝教學（Gatekeeper 放行、校驗、數據位置、常見問題）見 **[v2.6.0 發佈說明與 macOS 安裝教程](docs/发布说明-v2.6.0.md)**（English: [Release Notes & macOS Guide](docs/RELEASE-NOTES-v2.6.0.md)）。

## 檢查更新

軟件內置更新入口：**設置 → 安裝信息與下載目錄 → 檢查更新**。
點擊後會向本倉庫的 GitHub Releases API 查詢最新版本：

- 有新版本：顯示「發現新版本」並給出「前往下載」按鈕（打開最新 Release 頁）。
- 已是最新：顯示「已是最新版本」。
- 離線 / 網絡異常：顯示可讀的錯誤提示，不影響軟件正常使用。

桌面版設置裏還有「啓動時檢查更新」開關（默認開啓）。

---

## 從源碼運行

需要 Python 3.9+（已在 3.13 驗證）：

```bash
git clone https://github.com/zztxing/skilldock.git
cd skilldock
python server.py                # 默認端口 8765，自動打開瀏覽器
python server.py --port 9000    # 指定端口
python server.py --no-browser   # 不自動開瀏覽器
```

瀏覽器打開 `http://127.0.0.1:8765/`。服務只監聽 `127.0.0.1`，不對外暴露。按 `Ctrl+C` 停止；端口被佔用會自動順延。

## 從源碼構建 exe

構建依賴已放在 `_build/deps`（不污染系統 Python）。**每次發佈前先遞增版本號**：

```bash
python _build/bump_version.py            # 補丁號 +1；也支持 minor/major/X.Y.Z
python _build/make_logo.py               # 生成 Logo 與版本資源（需 Pillow）
python _build/build.py                   # 瀏覽器版：主程序 + 安裝嚮導（需 PyInstaller）
python _build/package.py                 # 組裝瀏覽器版發行包
cd _build/desktop && python build_all.py # 桌面版：後端 + 便攜版 + 安裝版（需 Electron）
python package_desktop.py                # 組裝桌面版發行包
```

版本號唯一數據源是根目錄 `VERSION.json`，其餘腳本、前端、exe 屬性、發行包命名全部自動同步。

---

## 核心功能

### 查看
- 掃描所有已配置智能體的 Skill 目錄，解析 `SKILL.md` frontmatter（`name` / `description` / `category` / `version` / `author` 等）。
- 自動歸類到 10 箇中文分類；總覽頁有分類環形圖、智能體接入條、統計卡與最近操作。
- 技能庫支持按分類 / 智能體 / 關鍵詞篩選與四種排序；點卡片看詳情、文件清單與 `SKILL.md` 原文。

### 管理
- **推送**：把 Skill 複製到另一個智能體目錄，或把卡片拖到左側投遞區。
- **移除**：移到回收站（`data/backup/`），可恢復或永久刪除；只讀目錄禁止刪除。
- **安裝**：本地文件夾、本地 ZIP、遠程 ZIP 鏈接；自動定位含 `SKILL.md` 的根目錄，校驗 ZIP 路徑遍歷。
- **智能體配置**：修改適配器路徑、設默認目標、創建缺失目錄、掃描未接管目錄。

### 查找
- 對接 SkillHub 公開接口搜索 / 下載技能。
- GitHub 倉庫搜索，一鍵下載安裝。
- 網絡不可用時降級到內置精選資源；也支持直接粘貼遠程 ZIP 鏈接。

---

## 目錄結構

```
SkillDock/
├── server.py            # 本地服務：掃描/解析/管理/網絡源，全部標準庫
├── agents.json          # 智能體適配器配置
├── start.bat            # 一鍵啓動
├── VERSION.json         # 版本號唯一數據源
├── logo.ico / logo.png  # 品牌圖標（沐風Design）
├── assets/              # Logo 源件 ICO / PNG / SVG
├── static/
│   ├── index.html / app.css / app.js / favicon.svg
│   └── icons/           # 各智能體官方圖標
├── _build/              # exe 構建腳本
└── data/                # 運行時數據（自動生成，不入倉庫）
```

## 適配器怎麼加

編輯 `agents.json` 的 `agents` 數組，或在界面「智能體」頁改路徑。字段：

| 字段 | 說明 |
|---|---|
| `id` | 唯一標識 |
| `name` / `badge` / `color` / `color2` | 顯示名、徽章字母、漸變色 |
| `icon` | 圖標路徑（`/icons/xxx.svg`） |
| `featured` | 是否顯示在總覽的智能體橫條 |
| `paths` | 要掃描的 skill 根目錄列表，支持 `~` 開頭 |
| `install_to` | 安裝 / 推送的默認落點 |
| `readonly_paths` | 只讀目錄：可查看、可向外推送，但禁止刪除 |

---

## 安全與隱私

- 服務只監聽 `127.0.0.1`，不對外暴露；路徑穿越有校驗。
- 本地技能數據、配置、日誌全部留在本機，不上傳。
- 唯一聯網場景：搜索 / 安裝網絡技能、檢查 GitHub 更新（僅讀取 Release 信息）。

## 許可證

MIT License，詳見 [LICENSE](LICENSE)。
