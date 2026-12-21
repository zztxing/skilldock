# SkillDock User Guide

> Local Skill Console · bring the skills scattered across your AI agents into one place.
> Designed by **Mufeng Design** · Current version v2.6.0
> 中文版：[使用指南](使用指南.md)

SkillDock is a desktop app that runs **entirely on your machine** — it works offline and never uploads your skill data. It unifies skills from WorkBuddy, Gemini, Claude, Cursor, Qoder, ChatGPT and more: scan, classify, search, **drag-and-drop push across agents**, remove, and install from the web. The interface is available in Simplified Chinese / English / Traditional Chinese.

---

## 1. The Overview screen

![Overview](screenshots/01-overview.png)

The app opens on **Overview**:

- **Gradient stat cards** — total skills indexed and number of connected agents, with animated wave curves.
- **Category donut chart** — see the share of each category at a glance (Video & Film, Development, Design & Visual, Content Creation…).
- **Connected agents strip** — skill count per agent; click any agent to jump to its filtered skill list.
- **Quick drop zone (left)** — agent icons that act as push targets (see the drag section below).
- **Bottom stats** — total skills, agents and files.

> Palette: soft purple→blue gradient + translucent white glass cards, 20–28px radii, light / dark themes.

---

## 2. Library: all your skills in one place

![Library grid](screenshots/02-library.png)

Click **Library** in the sidebar. Every skill is a card showing:

- gradient icon + display / folder name, one-line description
- **category tag** and **source agent badge** (official icon)
- file count, size and last-updated time
- four actions: **Details / Push / Folder / Remove**

The toolbar offers:

- **Search** across name, description, author and category
- **Agent filter**, **sort** (name / modified / agent / category)
- **Merge duplicates** — collapse same-named skills installed on several agents
- **Refresh** — rescan local directories

Category chips filter instantly (e.g. only "Video & Film").

---

## 3. ⭐ Core highlight: drag-and-drop skill pushing

This is SkillDock's signature feature — **push a skill from one agent to another like dragging a file**.

### 3.1 The problem it solves

A good skill (say, a financial-report analyzer) may be wanted in WorkBuddy, Claude and Cursor. The old way: find the source folder → copy → paste into each target's skills directory → double-check the path. Error-prone and repetitive. SkillDock turns all of that into **one drag**.

### 3.2 Three steps

**Step 1 — pick up the card.** In Library, hold any skill card; it turns translucent and lifts slightly, indicating it's "grabbed".

![Library cards](screenshots/02-library.png)

**Step 2 — drag onto a target agent.** Move it over an icon in the left **Quick Drop Zone**. The target highlights with a blue-purple gradient, blue border and pulsing glow, plus a hint "Release to push to WorkBuddy" so you know exactly what will happen.

![Drag hover highlight](screenshots/03-drag-hover.png)

**Step 3 — release.** SkillDock immediately copies the whole skill into the target agent's folder. The source is unchanged and a "Pushed to WorkBuddy" toast appears; the list refreshes and the target's count increments.

### 3.3 Safety

- **Name conflict protection**: if the target already has a same-named skill, nothing is silently overwritten — a confirmation explains that the source folder will fully replace the target.
- **Source untouched**: pushing copies, never moves.
- **Instantly visible**: the UI rescans right after a push.

### 3.4 Alternative: precise push dialog

If you prefer to confirm source and target first, click a card's **Push** button:

![Push confirmation dialog](screenshots/04-push-modal.png)

The dialog shows the **source** skill + its agent (with icon), a **target agent** dropdown with each agent's skill count, and a **Start push** button. Drag is for speed; the dialog is for certainty — both share the same safe push logic.

---

## 4. Skill details

![Detail drawer](screenshots/05-detail.png)

Open any card to see:

- full description
- basic info: path, source agent, version, files / size, last updated, author
- **file list** — exactly which files make up the skill
- **raw SKILL.md** — read the definition inside the app, no file manager needed
- quick actions: push to another agent / open folder / remove

---

## 5. Discover: find & install skills

![Discover](screenshots/09-discover.png)

The **Discover** page searches SkillHub and GitHub for skills and installs them with one click:

- type a query or tap a quick term (PDF, Excel, UI design, video editing…)
- choose a source: **SkillHub Community / GitHub Repos / Featured**
- pick the **Install to** target agent
- click **Install now** on any result — downloads are verified and installed into the chosen agent

You can also install from a **local folder, local ZIP, or remote ZIP URL** at the bottom of the page. The folder/archive must contain `SKILL.md`; paths are validated and name conflicts ask before overwriting.

---

## 6. Settings, updates & language

![Settings](screenshots/06-settings.png)

Settings includes:

- install info and downloads folder
- **Check for updates** — reads the latest GitHub release and opens the correct desktop installer (see Auto Update below)
- scan-on-startup toggle and manual refresh
- agent management, and the **Recycle Bin** (removed skills can be restored, never silently deleted)
- **Interface Language** — switch between 简体中文 / English / 繁體中文; remembered across restarts

### Auto update

**Settings → Installation & Downloads → Check for updates** queries this repo's GitHub Releases API:

- newer version found → "New version available" + a **Go to download** button
- up to date → "You're up to date"
- offline → a readable error; the app keeps working normally

Desktop edition also has a **Check updates on startup** toggle (on by default).

---

## 7. Dark mode

![Dark mode library](screenshots/07-dark-library.png)

Click the moon icon in the top bar to switch themes. Cards, donut chart, drag highlights and toasts are all adapted for comfortable night use.

---

## 8. Why SkillDock

| Strength | What it means |
|---|---|
| **Local & privacy-first** | Python stdlib backend, no third-party runtime, works offline, data never leaves your machine |
| **Multi-agent in one UI** | WorkBuddy / Gemini / Claude / Cursor / Qoder / ChatGPT unified, official icons, click-to-filter |
| **Drag-and-drop push** | One drag copies a skill to another agent, with conflict protection and instant refresh |
| **Smart classification & search** | Auto categories + donut + full-text search + merge duplicates |
| **Details at a glance** | Read SKILL.md and file lists in-app |
| **Safe removal** | Recycle Bin with restore — no accidental permanent deletes |
| **Auto update entry** | Built-in GitHub version check with direct installer link |
| **Multilingual** | Simplified Chinese / English / Traditional Chinese, switch anytime |
| **Beautiful & animated** | Purple-blue glassmorphism, rounded cards, number roll, drag glow, light/dark themes |
| **Ready to run** | Standalone desktop exe — no Python, no setup |

---

## 9. Quick start

1. Download the latest build from [Releases](https://github.com/zztxing/skilldock/releases/latest):
   - **Windows**: `SkillDock-Desktop-v2.6.0-Setup.exe` (recommended) or `-Portable.exe`.
   - **macOS (Apple Silicon)**: `SkillDock-2.6.0-macOS-arm64.zip` — unzip, drag `SkillDock.app` into Applications. On first launch, Control-click the app → Open (or run `xattr -cr /Applications/SkillDock.app`) to pass Gatekeeper.
2. Install, or just run the portable build.
3. First launch auto-scans your agents' skill folders.
4. Search / filter in **Library**; open a card for details.
5. **Try dragging**: hold a skill card, drop it onto an agent on the left, release to push.
6. Set your language in **Settings → Appearance → Interface Language** and keep updates current via **Check for updates**.
