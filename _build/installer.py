# -*- coding: utf-8 -*-
"""
SkillDock 安装向导（单文件 exe）
内嵌主程序 exe、Logo、版本号与配置，启动本地向导页面完成安装。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
import winreg
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = "SkillDock"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SkillDock"

BUNDLE = Path(getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parent)
PAYLOAD_EXE = BUNDLE / "payload" / "SkillDock.exe"
UI_HTML = BUNDLE / "installer_ui.html"
VER_JSON = BUNDLE / "VERSION.json"
AGENTS = BUNDLE / "agents.json"
ASSETS = BUNDLE / "assets"


def _read_version():
    """版本号唯一数据源：读取随安装向导内嵌的 VERSION.json。"""
    for vf in (VER_JSON, Path(__file__).resolve().parent.parent / "VERSION.json"):
        try:
            d = json.loads(vf.read_text(encoding="utf-8"))
            v = str(d.get("version") or "").strip()
            if v:
                return v, str(d.get("build") or "")
        except Exception:
            continue
    return "2.0.0", "2026-12-14"


APP_VERSION, BUILD_DATE = _read_version()

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_last_result: dict = {}


def q(s: str) -> str:
    """PowerShell 单引号字符串转义。"""
    return str(s).replace("'", "''")


def ps_run(script: str, timeout: int = 45):
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    cmd = ["powershell.exe", "-NoProfile", "-NonInteractive",
           "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc]
    r = subprocess.run(cmd, capture_output=True, timeout=timeout,
                       creationflags=CREATE_NO_WINDOW)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def ps_command(script: str) -> str:
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return "powershell.exe -NoProfile -ExecutionPolicy Bypass -EncodedCommand " + enc


def norm_path(raw: str) -> Path:
    s = os.path.expandvars(os.path.expanduser(str(raw).strip().strip('"')))
    p = Path(s)
    if not p.is_absolute():
        raise ValueError("请使用绝对路径：" + s)
    if len(p.parts) < 2:
        raise ValueError("安装目录不能是磁盘根目录：" + s)
    return p


def default_dirs():
    base = Path(os.environ.get("LOCALAPPDATA") or str(Path.home())) / "SkillDock"
    return str(base), str(base / "downloads")


def registry_exists() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY):
            return True
    except OSError:
        return False


def write_registry(inst: Path, dl: Path, uninstall_cmd: str):
    k = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_WRITE)
    vals = {
        "DisplayName": "SkillDock",
        "DisplayVersion": APP_VERSION,
        "Publisher": "沐风",
        "DisplayIcon": str(inst / "logo.ico"),
        "InstallLocation": str(inst),
        "UninstallString": uninstall_cmd,
        "HelpLink": "http://127.0.0.1:8765/",
        "URLInfoAbout": "本地 Skill 控制台",
        "NoModify": 1,
        "NoRepair": 1,
    }
    for name, value in vals.items():
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ if isinstance(value, str) else winreg.REG_DWORD, value)
    winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, 28000)
    winreg.CloseKey(k)


def make_shortcuts(inst: Path, dl: Path, desktop: bool, startmenu: bool):
    exe, ico = str(inst / "SkillDock.exe"), str(inst / "logo.ico")
    uninst = str(inst / "卸载 SkillDock.cmd")
    lines = [
        "$ErrorActionPreference = 'SilentlyContinue'",
        "function Mk($lnk, $target, $argline, $work, $icon) {",
        "  $s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)",
        "  $s.TargetPath = $target; $s.Arguments = $argline",
        "  $s.WorkingDirectory = $work; $s.IconLocation = $icon",
        "  $s.Description = 'SkillDock - Local Skill Control Center'; $s.Save()",
        "}",
        "$exe = '%s'; $ico = '%s'; $dir = '%s'; $dl = '%s'" % (q(exe), q(ico), q(str(inst)), q(str(dl))),
    ]
    if desktop:
        lines += [
            "$desk = [Environment]::GetFolderPath('Desktop')",
            "Mk (Join-Path $desk 'SkillDock.lnk') $exe '' $dir $ico",
        ]
    if startmenu:
        lines += [
            "$sd = Join-Path $env:APPDATA 'Microsoft\\Windows\\Start Menu\\Programs\\SkillDock'",
            "New-Item -ItemType Directory -Path $sd -Force | Out-Null",
            "Mk (Join-Path $sd 'SkillDock.lnk') $exe '' $dir $ico",
            "Mk (Join-Path $sd '下载目录.lnk') $dl '' $dl $ico",
            "Mk (Join-Path $sd '卸载 SkillDock.lnk') '%s' '' $dir $ico" % q(uninst),
        ]
    rc, out, err = ps_run("\n".join(lines))
    if rc != 0 and err.strip():
        raise RuntimeError("创建快捷方式失败：" + err.strip()[:300])
    return rc == 0


def write_uninstaller(inst: Path, dl: Path) -> str:
    script = """
$ErrorActionPreference = 'SilentlyContinue'
$dir = '%s'
$exe = Join-Path $dir 'SkillDock.exe'
if (Test-Path $exe) { & $exe --stop | Out-Null }
Start-Sleep -Milliseconds 800
$desk = [Environment]::GetFolderPath('Desktop')
Remove-Item (Join-Path $desk 'SkillDock.lnk') -Force
$sd = Join-Path $env:APPDATA 'Microsoft\\Windows\\Start Menu\\Programs\\SkillDock'
Remove-Item $sd -Recurse -Force
Remove-Item 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\SkillDock' -Recurse -Force
foreach ($n in @('SkillDock.exe','logo.ico','logo.png','SkillDock.svg','VERSION.json','VERSION.txt')) {
  Remove-Item (Join-Path $dir $n) -Force
}
Write-Host ''
Write-Host 'SkillDock uninstalled.'
Write-Host 'Your downloads and data folders were kept:'
Write-Host ('  ' + '%s')
Write-Host ('  ' + $dir)
Write-Host ''
Read-Host 'Press ENTER to close'
""" % (q(str(inst)), q(str(dl)))
    cmd_path = inst / "卸载 SkillDock.cmd"
    content = "@echo off\r\nchcp 65001 >nul\r\ntitle SkillDock Uninstall\r\n" + ps_command(script) + "\r\n"
    cmd_path.write_text(content, encoding="utf-8", newline="\r\n")
    return '"%s"' % cmd_path


def perform_install(cfg: dict) -> dict:
    global _last_result
    inst = norm_path(cfg.get("installDir", ""))
    dl = norm_path(cfg.get("downloadDir", ""))
    desktop = bool(cfg.get("desktop", True))
    startmenu = bool(cfg.get("startmenu", True))

    if str(inst).lower() == str(dl).lower():
        raise ValueError("安装目录与下载目录不能是同一个目录")
    if not PAYLOAD_EXE.exists():
        raise RuntimeError("安装包内缺少主程序 payload/SkillDock.exe")

    inst.mkdir(parents=True, exist_ok=True)
    dl.mkdir(parents=True, exist_ok=True)
    (inst / "data").mkdir(exist_ok=True)
    (inst / "data" / "backup").mkdir(exist_ok=True)
    (inst / "data" / "cache").mkdir(exist_ok=True)

    target_exe = inst / "SkillDock.exe"
    if target_exe.exists():
        # 升级安装：先请旧实例退出，避免文件被占用
        try:
            subprocess.run([str(target_exe), "--stop"], timeout=8,
                           capture_output=True, creationflags=CREATE_NO_WINDOW)
        except Exception:
            pass
        time.sleep(0.6)
    try:
        shutil.copy2(PAYLOAD_EXE, target_exe)
    except PermissionError:
        raise RuntimeError("SkillDock.exe 正在运行，请先退出后重新安装")

    # 版本号
    vinfo = {"name": APP_NAME, "version": APP_VERSION, "build": BUILD_DATE,
             "product": "本地 Skill 控制台", "publisher": "沐风",
             "edition": "Windows 安装版", "installDir": str(inst),
             "downloadDir": str(dl), "installedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    (inst / "VERSION.json").write_text(json.dumps(vinfo, ensure_ascii=False, indent=2), encoding="utf-8")
    (inst / "VERSION.txt").write_text("SkillDock %s (build %s)\n" % (APP_VERSION, BUILD_DATE), encoding="utf-8")

    # 可编辑配置（升级时保留用户已有配置）
    if not (inst / "agents.json").exists() and AGENTS.exists():
        shutil.copy2(AGENTS, inst / "agents.json")

    settings_path = inst / "data" / "settings.json"
    settings = {}
    try:
        if settings_path.exists():
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except Exception:
        settings = {}
    settings.setdefault("theme", "light")
    settings.setdefault("defaultAgent", "workbuddy")
    settings["downloadDir"] = str(dl)
    settings_path.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")

    # Logo 图标
    for src_name, dst_name in (("SkillDock.ico", "logo.ico"), ("SkillDock.png", "logo.png"),
                               ("SkillDock.svg", "SkillDock.svg")):
        src = ASSETS / src_name
        if src.exists():
            shutil.copy2(src, inst / dst_name)

    uninstall_cmd = write_uninstaller(inst, dl)
    shortcuts_ok = make_shortcuts(inst, dl, desktop, startmenu)
    write_registry(inst, dl, uninstall_cmd)

    result = {
        "ok": True, "installDir": str(inst), "downloadDir": str(dl),
        "version": APP_VERSION, "build": BUILD_DATE,
        "exe": str(target_exe), "logo": str(inst / "logo.ico"),
        "versionFile": str(inst / "VERSION.json"),
        "shortcuts": shortcuts_ok,
        "files": sorted(p.name for p in inst.iterdir()),
    }
    _last_result = result
    return result


def launch_app():
    inst = Path(_last_result.get("installDir") or default_dirs()[0])
    exe = inst / "SkillDock.exe"
    if not exe.exists():
        raise RuntimeError("主程序不存在：" + str(exe))
    subprocess.Popen([str(exe)], cwd=str(inst), close_fds=True)
    return True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def ok(self, obj):
        self._send(200, json.dumps({"ok": True, **obj}, ensure_ascii=False).encode("utf-8"))

    def fail(self, msg, code=400):
        self._send(code, json.dumps({"ok": False, "error": str(msg)}, ensure_ascii=False).encode("utf-8"))

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        p = self.path.split("?")[0]
        try:
            if p in ("/", "/index.html"):
                return self._send(200, UI_HTML.read_bytes(), "text/html; charset=utf-8")
            if p == "/logo.png":
                return self._send(200, (ASSETS / "SkillDock.png").read_bytes(), "image/png")
            if p == "/favicon.ico":
                return self._send(200, (ASSETS / "SkillDock.ico").read_bytes(), "image/x-icon")
            if p == "/api/defaults":
                inst, dl = default_dirs()
                return self.ok({"installDir": inst, "downloadDir": dl,
                                "version": APP_VERSION, "build": BUILD_DATE,
                                "existing": registry_exists()})
            return self.fail("Not Found", 404)
        except Exception as e:
            return self.fail(e, 500)

    def do_POST(self):
        p = self.path.split("?")[0]
        b = self.body()
        try:
            if p == "/api/install":
                return self.ok(perform_install(b))
            if p == "/api/launch":
                launch_app()
                return self.ok({"launched": True})
            if p == "/api/open":
                target = Path(str(b.get("path", "")))
                if not target.exists():
                    return self.fail("路径不存在", 404)
                os.startfile(str(target))  # noqa
                return self.ok({})
            if p == "/api/quit":
                threading.Timer(0.4, lambda: os._exit(0)).start()
                return self.ok({"stopping": True})
            return self.fail("Not Found", 404)
        except Exception as e:
            traceback.print_exc()
            return self.fail(e, 500)


def free_port(start=8917):
    for p in range(start, start + 30):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--silent", action="store_true", help="无人值守安装（用于自动化验证）")
    ap.add_argument("--dir", default="")
    ap.add_argument("--downloads", default="")
    ap.add_argument("--no-shortcuts", action="store_true")
    ap.add_argument("--result", default="", help="静默安装结果写入的 JSON 路径")
    ap.add_argument("--no-browser", action="store_true", help="不自动打开浏览器（自动化验证用）")
    args = ap.parse_args()

    if args.silent:
        inst, dl = default_dirs()
        cfg = {"installDir": args.dir or inst, "downloadDir": args.downloads or (str(Path(args.dir or inst) / "downloads")),
               "desktop": not args.no_shortcuts, "startmenu": not args.no_shortcuts}
        result = perform_install(cfg)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.result:
            Path(args.result).write_text(text, encoding="utf-8")
        # 控制台只输出 ASCII，避免无窗口 exe 的编码差异导致中文乱码
        print("INSTALL OK | version=%s | dir=%s" % (APP_VERSION, result["installDir"]))
        return

    port = free_port()
    if not port:
        raise RuntimeError("找不到可用的本地端口")
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = "http://127.0.0.1:%d/" % port
    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    # 兜底：最多后台驻留 15 分钟
    t = threading.Timer(900, lambda: os._exit(0))
    t.daemon = True
    t.start()
    srv.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        try:
            (Path(tempfile.gettempdir()) / "SkillDock-Setup-error.log").write_text(
                traceback.format_exc(), encoding="utf-8")
        except Exception:
            pass
        raise
