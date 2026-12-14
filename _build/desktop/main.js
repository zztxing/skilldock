/* SkillDock Desktop - Electron 主进程
 * 职责：启动内嵌 Python 服务、创建原生窗口、设置持久化、生命周期管理。
 */
const { app, BrowserWindow, ipcMain, shell, Tray, Menu, dialog, nativeImage } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const net = require('net');

// 关键：WorkBuddy 环境注入了 ELECTRON_RUN_AS_NODE=1，会让 Electron 以纯 Node 模式启动。
delete process.env.ELECTRON_RUN_AS_NODE;

const IS_WIN = process.platform === 'win32';
const APP_NAME = 'SkillDock';
const APP_VERSION = '2.0.0';

// 目录解析：开发态从源码运行，打包态从 exe 所在目录运行
const IS_PACKED = app.isPackaged;
const EXE_DIR = path.dirname(app.getPath('exe'));
const APP_DIR = IS_PACKED ? path.join(process.resourcesPath, 'app') : __dirname;
const BACKEND_DIR = IS_PACKED ? path.join(process.resourcesPath, 'backend') : path.join(__dirname, 'backend');
const USER_DATA = app.getPath('userData');

// 用户数据目录：便携版用原始 exe 所在目录，安装版用 exe 目录，否则退回 userData
function resolveHome() {
  // electron-builder portable 会设置该变量，指向用户双击的原始 exe 目录，
  // 而不是 %TEMP% 解压目录。这是数据持久化的关键。
  const portableDir = process.env.PORTABLE_EXECUTABLE_DIR;
  const candidates = [];
  if (portableDir && fs.existsSync(portableDir)) candidates.push(portableDir);
  candidates.push(EXE_DIR, USER_DATA);
  for (const dir of candidates) {
    try {
      const t = path.join(dir, '.writetest');
      fs.writeFileSync(t, 'ok');
      fs.unlinkSync(t);
      return dir;
    } catch (e) { /* 不可写，试下一个 */ }
  }
  return USER_DATA;
}
const HOME_DIR = resolveHome();
const DATA_DIR = path.join(HOME_DIR, 'data');
const SETTINGS_FILE = path.join(DATA_DIR, 'settings.json');
const LOGO = path.join(APP_DIR, 'assets', 'logo.ico');

let serverProc = null;
let mainWindow = null;
let tray = null;
let serverPort = 0;
let quitting = false;

// ---------------- 设置 ----------------
const DEFAULT_SETTINGS = {
  theme: 'light',
  defaultAgent: 'workbuddy',
  downloadDir: '',
  autoLaunch: false,        // 开机自启动
  minimizeToTray: true,     // 关闭按钮最小化到托盘
  startMinimized: false,    // 启动即最小化
  autoScan: true,           // 启动自动扫描
  animations: true,         // 界面动效
  soundNotify: false,       // 操作提示音
  checkUpdates: true,       // 启动检查更新
  windowWidth: 1440,
  windowHeight: 900,
};

function loadSettings() {
  try {
    const o = JSON.parse(fs.readFileSync(SETTINGS_FILE, 'utf8'));
    return Object.assign({}, DEFAULT_SETTINGS, o);
  } catch (e) {
    return Object.assign({}, DEFAULT_SETTINGS);
  }
}
function saveSettings(patch) {
  const s = Object.assign(loadSettings(), patch || {});
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(SETTINGS_FILE, JSON.stringify(s, null, 2), 'utf8');
  return s;
}
let settings = loadSettings();

// ---------------- 工具 ----------------
function findFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const port = srv.address().port;
      srv.close(() => resolve(port));
    });
  });
}

function serverExe() {
  const candidates = IS_PACKED
    ? [path.join(BACKEND_DIR, 'skilldock-server.exe')]
    : [path.join(BACKEND_DIR, 'skilldock-server.exe'), path.join(BACKEND_DIR, 'server.py')];
  for (const c of candidates) if (fs.existsSync(c)) return c;
  return null;
}

function startServer(port) {
  const exe = serverExe();
  if (!exe) throw new Error('找不到后端服务: ' + BACKEND_DIR);
  const args = [exe, '--port', String(port), '--no-browser'];
  let cmd = exe;
  if (exe.endsWith('.py')) {
    cmd = process.execPath; // 开发态用 electron 的 node 跑 python? 不行 -> 交由外部 python
    return null;
  }
  const env = Object.assign({}, process.env, {
    SKILLDOCK_HOME: HOME_DIR,
    SKILLDOCK_DESKTOP: '1',
  });
  // 清掉可能干扰子进程的代理变量（本地回环不需要代理）
  delete env.ELECTRON_RUN_AS_NODE;
  serverProc = spawn(cmd, args.slice(1), {
    cwd: path.dirname(exe), env, windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  serverProc.stdout.on('data', d => log('[server] ' + d.toString().trim()));
  serverProc.stderr.on('data', d => log('[server:err] ' + d.toString().trim()));
  serverProc.on('exit', (code) => {
    log('server exited code=' + code);
    if (!quitting && code !== 0) {
      // 服务异常退出，提示用户
      dialog.showErrorBox(APP_NAME, '本地服务意外退出（代码 ' + code + '）。请重新启动软件。');
    }
  });
  return serverProc;
}

function log(msg) {
  try {
    const f = path.join(DATA_DIR, 'desktop.log');
    fs.mkdirSync(DATA_DIR, { recursive: true });
    fs.appendFileSync(f, '[' + new Date().toISOString() + '] ' + msg + '\n');
  } catch (e) { /* ignore */ }
}

function waitForServer(port, timeoutMs = 15000) {
  const start = Date.now();
  return new Promise((resolve, reject) => {
    const tick = () => {
      const req = require('http').get({ host: '127.0.0.1', port, path: '/api/health', timeout: 1000 }, res => {
        res.resume();
        if (res.statusCode === 200) resolve();
        else retry();
      });
      req.on('error', retry);
      req.on('timeout', () => { req.destroy(); retry(); });
      function retry() {
        if (Date.now() - start > timeoutMs) reject(new Error('服务启动超时'));
        else setTimeout(tick, 200);
      }
    };
    tick();
  });
}

// ---------------- 窗口 ----------------
function createWindow() {
  const win = new BrowserWindow({
    width: settings.windowWidth || 1440,
    height: settings.windowHeight || 900,
    minWidth: 1024, minHeight: 680,
    title: APP_NAME,
    icon: fs.existsSync(LOGO) ? LOGO : undefined,
    backgroundColor: '#F5F6FF',
    show: !settings.startMinimized,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(APP_DIR, 'preload.js'),
      spellcheck: false,
    },
  });
  mainWindow = win;

  const initialView = process.env.SKILLDOCK_VIEW || '';
  win.loadURL('http://127.0.0.1:' + serverPort + '/' + (initialView ? '#' + initialView : ''));

  // 外链用系统浏览器打开，不劫持
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('http://127.0.0.1:' + serverPort)) return { action: 'allow' };
    shell.openExternal(url);
    return { action: 'deny' };
  });

  win.on('close', (e) => {
    if (quitting) return;
    if (settings.minimizeToTray && tray) {
      e.preventDefault();
      win.hide();
    }
  });
  win.on('closed', () => { mainWindow = null; });
  win.on('resize', () => {
    if (win.isMaximized()) return;
    const [w, h] = win.getSize();
    saveSettings({ windowWidth: w, windowHeight: h });
  });
  return win;
}

function createTray() {
  if (!fs.existsSync(LOGO)) return;
  try {
    tray = new Tray(nativeImage.createFromPath(LOGO));
    tray.setToolTip(APP_NAME + ' ' + APP_VERSION);
    const menu = Menu.buildFromTemplate([
      { label: '打开 ' + APP_NAME, click: () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } else createWindow(); } },
      { type: 'separator' },
      { label: '退出', click: () => quitApp() },
    ]);
    tray.setContextMenu(menu);
    tray.on('double-click', () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } });
  } catch (e) { log('tray failed: ' + e.message); }
}

function quitApp() {
  quitting = true;
  if (tray) { try { tray.destroy(); } catch (e) {} tray = null; }
  if (serverProc && !serverProc.killed) {
    try { serverProc.kill(); } catch (e) {}
  }
  app.quit();
}

// ---------------- 开机自启 ----------------
function setAutoLaunch(enabled) {
  if (!IS_WIN) return { ok: false, error: '仅支持 Windows' };
  try {
    const reg = require('child_process');
    const runKey = 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run';
    if (enabled) {
      const exe = app.getPath('exe');
      reg.execFileSync('reg', ['add', runKey, '/v', APP_NAME, '/t', 'REG_SZ', '/d', '"' + exe + '"', '/f'], { windowsHide: true });
    } else {
      reg.execFileSync('reg', ['delete', runKey, '/v', APP_NAME, '/f'], { windowsHide: true, stdio: 'ignore' });
    }
    return { ok: true };
  } catch (e) {
    return { ok: false, error: e.message };
  }
}

// ---------------- IPC ----------------
function setupIPC() {
  ipcMain.handle('desktop:meta', () => ({
    version: APP_VERSION,
    electron: process.versions.electron,
    packed: IS_PACKED,
    installDir: HOME_DIR,
    downloadDir: settings.downloadDir || path.join(HOME_DIR, 'downloads'),
    dataDir: DATA_DIR,
    exePath: app.getPath('exe'),
    platform: process.platform,
  }));
  ipcMain.handle('desktop:getSettings', () => loadSettings());
  ipcMain.handle('desktop:setSettings', (e, patch) => {
    const old = loadSettings();
    const next = saveSettings(patch);
    settings = next;
    if (patch && 'autoLaunch' in patch) setAutoLaunch(!!patch.autoLaunch);
    if (patch && 'minimizeToTray' in patch) {
      // 开关即时生效：无需重建托盘，close 事件读取 settings
    }
    if (patch && 'theme' in patch && mainWindow) {
      mainWindow.webContents.send('desktop:theme', patch.theme);
    }
    return { ok: true, data: next, old };
  });
  ipcMain.handle('desktop:openPath', async (e, p) => {
    try {
      if (!p) return { ok: false, error: '路径为空' };
      const abs = path.isAbsolute(p) ? p : path.join(HOME_DIR, p);
      await shell.openPath(abs);
      return { ok: true };
    } catch (err) { return { ok: false, error: err.message }; }
  });
  ipcMain.handle('desktop:selectDir', async () => {
    const r = await dialog.showOpenDialog(mainWindow, { properties: ['openDirectory'] });
    return r.canceled ? { ok: false } : { ok: true, path: r.filePaths[0] };
  });
  ipcMain.handle('desktop:quit', () => { setImmediate(quitApp); return { ok: true }; });
  ipcMain.handle('desktop:restart', () => {
    app.relaunch(); setImmediate(quitApp); return { ok: true };
  });
  ipcMain.handle('desktop:windowMinimize', () => { if (mainWindow) mainWindow.minimize(); return { ok: true }; });
  ipcMain.handle('desktop:windowMaximize', () => {
    if (mainWindow) { mainWindow.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize(); }
    return { ok: true };
  });
  ipcMain.handle('desktop:windowClose', () => { quitApp(); return { ok: true }; });
}

// ---------------- 启动 ----------------
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) { if (mainWindow.isMinimized()) mainWindow.restore(); mainWindow.show(); mainWindow.focus(); }
  });

  app.whenReady().then(async () => {
    // 去掉 Windows 默认的 File/Edit/View/Window/Help 菜单栏，保持原生窗口干净统一
    Menu.setApplicationMenu(null);
    log('=== SkillDock Desktop ' + APP_VERSION + ' starting ===');
    try {
      serverPort = await findFreePort();
      log('port=' + serverPort + ' home=' + HOME_DIR);
      startServer(serverPort);
      await waitForServer(serverPort);
      // 把设置中的下载目录同步给后端（通过环境变量已传 HOME，这里写 settings）
      const dl = settings.downloadDir;
      if (dl) {
        try {
          require('http').request({
            host: '127.0.0.1', port: serverPort, path: '/api/settings', method: 'POST',
            headers: { 'Content-Type': 'application/json' },
          }, res => res.resume()).end(JSON.stringify({ data: {
            theme: settings.theme, defaultAgent: settings.defaultAgent, downloadDir: dl,
          }}));
        } catch (e) {}
      }
      createWindow();
      createTray();
      setupIPC();
      log('ready OK');
    } catch (e) {
      log('FATAL ' + (e && e.stack || e));
      dialog.showErrorBox(APP_NAME, '启动失败：' + (e && e.message || e));
      quitApp();
    }
  });

  app.on('window-all-closed', () => { if (!quitting) quitApp(); });
  app.on('before-quit', () => { quitting = true; if (serverProc && !serverProc.killed) { try { serverProc.kill(); } catch (e) {} } });
}
