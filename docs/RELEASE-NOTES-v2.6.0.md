# SkillDock v2.6.0 — Release Notes & macOS Installation Guide

> **Release date:** 2026-12-22 · **Version:** 2.6.0 · **Designed by Mufeng Design**
>
> 中文版：[发布说明与 macOS 安装教程](发布说明-v2.6.0.md) · [English](RELEASE-NOTES-v2.6.0.md)
>
> [Project README](../README.md) · [User Guide](USER-GUIDE.md) · [Download v2.6.0](https://github.com/zztxing/skilldock/releases/tag/v2.6.0) · [Issues](https://github.com/zztxing/skilldock/issues)

---

## At a glance

SkillDock v2.6.0 brings **native macOS support** to the local AI Skill console. It now ships as a self-contained desktop app for both **Windows 10/11 (64-bit)** and **macOS 12+ (Apple Silicon / M1–M4)**. Neither edition needs Python, Node.js, a browser, or an internet connection to run.

This document covers what changed in v2.6.0, every downloadable file, and a **step-by-step macOS installation tutorial** (including how to pass macOS Gatekeeper).

<p align="center">
  <img src="screenshots/01-overview.png" alt="SkillDock Overview" width="720">
</p>

---

## What's new in v2.6.0

### 🍎 Native macOS Apple Silicon edition
- **`SkillDock-2.6.0-macOS-arm64.zip`** contains a native `SkillDock.app` built on the official Electron `darwin-arm64` runtime, with a white squircle `icon.icns` and a proper `Info.plist` (`com.mufengdesign.skilldock`, macOS 12+).
- **Zero-dependency Node.js backend** (`_build/macos/backend.js`) bundled inside the `.app` — a full API port of `server.py` (scanning, `SKILL.md` frontmatter, categories, push, Recycle Bin, ZIP install, SkillHub/GitHub search, update check, settings). No Python runtime, no external binaries. 18 automated API tests pass.
- **macOS-native integration**: native menu bar with `Cmd+Q` / `Cmd+W` shortcuts, template tray icon that follows light/dark appearance, login-item startup, Dock click-to-restore, and data stored in `~/Library/Application Support/SkillDock/`.
- **18 macOS-ready agent adapters** — Windows drive-letter paths removed; paths use `~` for the home directory.
- **Platform-aware updater**: macOS checks GitHub Releases for `.zip` arm64 assets; Windows checks for `.exe` installers.
- **`install-macOS.command`** — an optional helper script that downloads and installs the app into `/Applications` automatically.

### ⭐ Carried forward from v2.5.0
- **Three UI languages**: 简体中文 / English / 繁體中文 — switch in **Settings → Appearance → Interface Language**, remembered across restarts.
- **Drag-and-drop skill pushing**: hold a skill card and drop it onto an agent icon on the left to copy it across agents. Source stays untouched; name conflicts ask before overwriting.
- **Library** with full-text search, category/agent filters, four sort modes, duplicate merging, and a detail drawer showing the raw `SKILL.md`.
- **Discover** market (SkillHub + GitHub) with one-click install and offline fallback; local folder / ZIP / remote ZIP install.
- **Recycle Bin** with restore, manual refresh, auto-scan toggle, built-in GitHub update checker, and light/dark themes.

<p align="center">
  <img src="screenshots/03-drag-hover.png" alt="Drag and drop to push a skill" width="720">
</p>

---

## Downloads (v2.6.0)

All files are attached to the [v2.6.0 Release](https://github.com/zztxing/skilldock/releases/tag/v2.6.0).

| File | Platform | Size | Description |
|---|---|---:|---|
| `SkillDock-2.6.0-macOS-arm64.zip` | macOS 12+ Apple Silicon | 96.74 MB | **Native macOS `.app`** (recommended for Mac) |
| `install-macOS.command` | macOS 12+ Apple Silicon | < 1 KB | Optional one-click download & install helper |
| `SkillDock-Desktop-v2.6.0-Setup.exe` | Windows 10/11 x64 | 88.53 MB | **Standalone desktop app** (recommended for Windows) |
| `SkillDock-Desktop-v2.6.0-Portable.exe` | Windows 10/11 x64 | 81.30 MB | Portable single exe, no install needed |
| `SkillDock-Browser-v2.6.0-Setup.exe` | Windows 10/11 x64 | 19.36 MB | Browser-edition installer |
| `SHA256.txt` | All | 491 B | Checksums for all five files above |

> Historical releases remain downloadable on the [Releases page](https://github.com/zztxing/skilldock/releases).

---

## Installing on macOS (Apple Silicon) — Step by Step

### Requirements
- **macOS 12 Monterey or later**
- **Apple Silicon** (M1 / M2 / M3 / M4). Intel Macs are **not** supported by this build.
- About 200 MB of free disk space after extraction. No Python, Node.js, or internet connection needed.

### Method A — Manual install (recommended)

1. **Download** `SkillDock-2.6.0-macOS-arm64.zip` from the [v2.6.0 Release](https://github.com/zztxing/skilldock/releases/tag/v2.6.0).
2. **Unzip** it in Finder (double-click the zip). You'll get `SkillDock.app`.
   - Safari usually unzips automatically; if macOS quarantines the archive, Control-click the zip → **Open**.
3. **Drag `SkillDock.app` into the Applications folder** (or `/Applications`).
4. **Open the app** by double-clicking `SkillDock.app` in Applications.
5. **First launch warning?** See [Passing Gatekeeper](#passing-gatekeeper-first-launch) below — this is normal for unsigned open-source apps.

### Method B — One-click install script

1. Download `install-macOS.command` from the Release assets (place it anywhere, e.g. `~/Downloads`).
2. Open **Terminal** and make it executable, then run it:
   ```bash
   chmod +x ~/Downloads/install-macOS.command
   ~/Downloads/install-macOS.command
   ```
   > If Finder blocks double-clicking the `.command` file, Control-click it → **Open**, or use the Terminal commands above.
3. The script downloads `SkillDock-2.6.0-macOS-arm64.zip` if missing, extracts it, copies `SkillDock.app` to `/Applications`, and clears the quarantine attribute with `xattr -cr`.
4. When it prints `Installed: /Applications/SkillDock.app`, you're done — open SkillDock from Launchpad or Applications.

### Passing Gatekeeper (first launch)

Because this open-source project is not signed with a paid Apple Developer certificate, macOS may show **"SkillDock.app cannot be opened because it is from an unidentified developer"**. Pick any one of these methods:

- **Option 1 (easiest):** In Finder, **Control-click** (or right-click) `SkillDock.app` → **Open** → **Open** in the confirmation dialog. macOS remembers your choice for this app.
- **Option 2 (Terminal):**
  ```bash
  xattr -cr /Applications/SkillDock.app
  ```
  Then double-click the app as usual.
- **Option 3 (System Settings):** **System Settings → Privacy & Security → Security**, find the blocked SkillDock message and click **Open Anyway**.

> If you see **"SkillDock.app is damaged and can't be opened"**, run `xattr -cr /Applications/SkillDock.app` — this is caused by the quarantine attribute, not a broken download. You can confirm integrity with `shasum -a 256` below.

### Verify your download

Compare the checksum against `SHA256.txt` in the Release:

```bash
cd ~/Downloads
shasum -a 256 SkillDock-2.6.0-macOS-arm64.zip
# Expected: 8e17e996b865cbe924333fc68fa23f6af8cfa86a93cd1b4907d5721de5753b09
```

### Where your data lives

| Item | Location |
|---|---|
| Settings, scan cache, runtime data | `~/Library/Application Support/SkillDock/` |
| Recycle Bin (removed skills) | `~/Library/Application Support/SkillDock/data/backup/` |
| Log-in startup | System Settings → General → Login Items → SkillDock |
| Agent paths | Edit in **Agents** page (defaults cover `~/.workbuddy/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.cursor/skills`, etc.) |

All skill data, configuration, and logs stay on your Mac. Nothing is uploaded.

### Updating & uninstalling on macOS

- **Update:** Open **Settings → Installation & Downloads → Check for updates**. The macOS build looks specifically for `SkillDock-x.y.z-macOS-arm64.zip`, downloads the new version, and shows the Release page. Install the new `.app` over the old one in `/Applications`.
- **Uninstall:** Quit SkillDock (or `Cmd+Q`), delete `/Applications/SkillDock.app`, and if you want to remove data too, delete `~/Library/Application Support/SkillDock/` and the SkillDock login item.

### macOS FAQ

| Question | Answer |
|---|---|
| Does it work on Intel Macs? | Not in v2.6.0 — this build is ARM64 only (Apple Silicon M1–M4). |
| Does it need Python or a browser? | No. The Node.js backend and UI are bundled inside `SkillDock.app`. |
| Why does macOS say "unidentified developer"? | The app is open-source and unsigned with an Apple Developer ID. Use Control-click → Open or `xattr -cr` (no ad-hoc signature is broken; all Electron binaries retain their official signatures). |
| Can I change the language? | Yes — **Settings → Appearance → Interface Language**: 简体中文 / English / 繁體中文. |
| Does it work offline? | Yes, except Discover market search and the GitHub update check. |

---

## Installing on Windows (brief)

1. Download `SkillDock-Desktop-v2.6.0-Setup.exe` (or `-Portable.exe`) and double-click.
2. The installer offers a destination folder and a downloads folder; the portable build runs directly without installing.
3. Verify with `certutil -hashfile SkillDock-Desktop-v2.6.0-Setup.exe SHA256` against `SHA256.txt`.
4. Windows 10/11 64-bit; no Python or internet required.

---

## First-run walkthrough

1. On first launch, SkillDock auto-scans your agents' skill folders. If you install skills later, click **Refresh** (or enable **Auto-scan on startup**) in Settings.
2. Pick your language in **Settings → Appearance → Interface Language**.
3. Explore **Overview** (stat cards, category donut, agent strip) and **Library** (search, filters, detail drawer with `SKILL.md`).
4. **Try the signature feature**: hold a skill card in Library, drag it onto an agent icon in the left drop zone, and release. The target highlights with a "Release to push" hint; the skill is copied with conflict protection.
5. Use **Discover** to search SkillHub / GitHub and install with one click, or **Settings → Check for updates** to stay current.

See the [User Guide](USER-GUIDE.md) for the full illustrated walkthrough.

---

## SHA256 checksums

```text
8e17e996b865cbe924333fc68fa23f6af8cfa86a93cd1b4907d5721de5753b09  SkillDock-2.6.0-macOS-arm64.zip
65c529268527fd1e37538b3a8c292f2cdba9dd751b34439e1e2067a89d905fdd  SkillDock-Desktop-v2.6.0-Setup.exe
0dd723f293f7784754550c0125209f27efcb1322699771c0f5b9ff4aaa900397  SkillDock-Desktop-v2.6.0-Portable.exe
c6c690b57ed85b9988254b4dc3eda44b8a32a7d421e8bdabc9155b581bb3a3e2  SkillDock-Browser-v2.6.0-Setup.exe
1ee71f58cdd428c301b610fa5d3cad60f2e042e02ca9b77d2f584b41cbb6277d  install-macOS.command
```

---

## Links

- **Release v2.6.0:** https://github.com/zztxing/skilldock/releases/tag/v2.6.0
- **Repository:** https://github.com/zztxing/skilldock
- **User Guide (English):** [docs/USER-GUIDE.md](USER-GUIDE.md)
- **中文使用指南：** [docs/使用指南.md](使用指南.md)
- **中文发布说明：** [docs/发布说明-v2.6.0.md](发布说明-v2.6.0.md)
- **Report a problem:** https://github.com/zztxing/skilldock/issues
