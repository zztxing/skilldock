# SkillDock — Local Skill Console

[简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **English**

> A desktop app that brings every AI agent's skills on your machine into one place. Scan, organize, search, push, remove and install skills — all locally, with nothing uploaded.
>
> **Zero dependencies**: Python standard-library backend + vanilla HTML/CSS/JS frontend. Works offline. Available in **Simplified Chinese / English / Traditional Chinese** (switch anytime in Settings).
>
> ✦ Designed by **Mufeng Design**

![SkillDock](assets/SkillDock-S-Transparent-source.png)

---

## What it looks like

<p align="center">
  <img src="docs/screenshots/01-overview.png" alt="Overview" width="720">
</p>

One screen for everything: gradient stat cards, a category donut chart, connected agents, and a quick drop zone.

## ⭐ Highlight: drag-and-drop skill pushing

**Drag a skill from one agent to another like a file.** Hold any skill card in the Library, drag it onto an agent icon on the left — the target lights up with a "Release to push" hint — and drop. The skill is copied over, the source stays untouched, and name conflicts ask before overwriting.

<p align="center">
  <img src="docs/screenshots/03-drag-hover.png" alt="Drag to push" width="720">
</p>

Full walkthrough (Library, push dialog, detail drawer, Discover market, Settings, dark mode): see the **[User Guide](docs/USER-GUIDE.md)** (中文: [使用指南](docs/使用指南.md)).

### 🌐 Multilingual UI

Switch interface language at **Settings → Appearance → Interface Language**: 简体中文 / English / 繁體中文. Your choice is remembered across restarts. The whole UI — navigation, buttons, dialogs, tooltips and status messages — is translated live.

---

## Download (recommended)

Grab the latest build from [Releases](../../releases/latest):

| File | Description |
|---|---|
| `SkillDock-Desktop-vX.Y.Z-Setup.exe` | **Standalone desktop app**, native window (recommended) |
| `SkillDock-Desktop-vX.Y.Z-Portable.exe` | Portable single exe, run without installing |
| `SkillDock-Browser-vX.Y.Z-Setup.exe` | Browser edition installer (opens UI in your system browser) |

- Windows 10 / 11 64-bit, **no Python and no internet required**.
- Every release is versioned; older builds stay downloadable.
- Each Release includes `SHA256.txt` — verify with `certutil -hashfile <file> SHA256`.

## Auto update

Built-in updater: **Settings → Installation & Downloads → Check for updates**. It queries this repo's GitHub Releases API and offers a "Go to download" button when a newer version exists. Desktop edition also has a "Check updates on startup" toggle (on by default).

---

## Run from source

Python 3.9+ (verified on 3.13):

```bash
git clone https://github.com/zztxing/skilldock.git
cd skilldock
python server.py                 # port 8765, opens browser
python server.py --port 9000     # custom port
python server.py --no-browser    # don't open a browser
```

Open `http://127.0.0.1:8765/`. The server binds to `127.0.0.1` only. `Ctrl+C` to stop; busy ports auto-increment.

## Build the exe

Build dependencies are vendored in `_build/deps`. **Bump the version before every release**:

```bash
python _build/bump_version.py            # patch +1; also minor/major/X.Y.Z
python _build/gen_i18n.py                # regenerate static/i18n.js (en + zh-TW)
python _build/make_logo.py               # logo & version resources (Pillow)
python _build/build.py                   # browser edition exe + installer (PyInstaller)
python _build/package.py                 # assemble browser release folder
cd _build/desktop && python build_all.py # desktop edition: backend + portable + setup (Electron)
python package_desktop.py                # assemble desktop release folder
```

`VERSION.json` is the single source of truth; scripts, frontend, exe metadata and package names all derive from it.

---

## Features

### View
- Scans configured agent skill folders and parses `SKILL.md` frontmatter (`name`, `description`, `category`, `version`, `author`, …).
- Auto-classifies into 10 categories; Overview shows a donut chart, agent strip, stat cards and recent activity.
- Library supports category / agent / keyword filters and four sort modes; open a card for details, file list and raw `SKILL.md`.

### Manage
- **Push**: copy a skill into another agent, or drop its card onto the target zone.
- **Remove**: moves to a local Recycle Bin (`data/backup/`), restorable or permanently deletable; read-only folders can't be deleted.
- **Install**: local folder, local ZIP or remote ZIP URL; auto-detects the `SKILL.md` root and validates ZIP paths.
- **Agent config**: edit adapter paths, set a default target, create missing folders, scan unmanaged folders.

### Discover
- Searches the public SkillHub API and GitHub repositories; one-click download & install.
- Falls back to built-in featured resources when offline; also accepts a raw remote ZIP URL.

---

## Project structure

```
SkillDock/
├── server.py            # local HTTP service: scan/parse/manage/network, stdlib only
├── agents.json          # agent adapter config
├── start.bat            # one-click start
├── VERSION.json         # single source of truth for version
├── logo.ico / logo.png  # brand icon (Mufeng Design)
├── assets/              # logo sources ICO / PNG / SVG
├── static/
│   ├── index.html / app.css / app.js / i18n.js / favicon.svg
│   └── icons/           # official agent icons
├── _build/              # exe build scripts (incl. gen_i18n.py)
└── data/                # runtime data (generated, not committed)
```

## Add an adapter

Edit the `agents` array in `agents.json`, or change paths in the Agents page. Fields:

| Field | Meaning |
|---|---|
| `id` | Unique identifier |
| `name` / `badge` / `color` / `color2` | Display name, badge letter, gradient colors |
| `icon` | Icon path (`/icons/xxx.svg`) |
| `featured` | Show in the Overview agent strip |
| `paths` | Skill root folders to scan, `~` allowed |
| `install_to` | Default install / push destination |
| `readonly_paths` | Read-only: view and push from, but never delete |

---

## Security & privacy

- Server listens on `127.0.0.1` only; path traversal is validated.
- Skill data, config and logs stay on your machine.
- Network is used only for searching / installing online skills and checking GitHub updates (read-only release metadata).

## License

MIT — see [LICENSE](LICENSE).
