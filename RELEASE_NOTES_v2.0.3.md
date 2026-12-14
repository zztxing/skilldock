# SkillDock v2.0.3

本地 Skill 控制台 · 独立桌面软件 · 由 沐风Design 设计

## 本次更新
- 修复「检查更新」下载入口：现在会准确指向桌面版安装程序，不再误选浏览器版。
- 新增 GitHub 更新入口：设置 → 安装信息 →「检查更新」，可一键核对最新版本并前往下载。
- 版本号统一为单一数据源（VERSION.json），全链路自动同步。

## 下载选择（Windows 10/11 64 位，无需 Python、无需联网）
| 文件 | 说明 |
|---|---|
| `SkillDock-Desktop-v2.0.3-Setup.exe` | **推荐**。独立桌面软件安装版，双击安装，原生窗口 |
| `SkillDock-Desktop-v2.0.3-Portable.exe` | 独立桌面软件便携版，免安装单文件，双击即用 |
| `SkillDock-Browser-v2.0.3-Setup.exe` | 浏览器版安装向导 |

## 更新方法
打开软件 → 设置 → 安装信息与下载目录 →「检查更新」；有新版本点击「前往下载」安装新版即可（旧版数据保留）。

## 校验
`SHA256.txt` 随包提供，可用 `certutil -hashfile <文件名> SHA256` 核对。
