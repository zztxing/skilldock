/* SkillDock macOS - Electron 原生主进程
 * 内嵌零依赖 Node.js 后端，无需 Python / 外部二进制，.app 完全自包含。
 */
const { app, BrowserWindow, ipcMain, shell, Tray, Menu, dialog, nativeImage } = require('electron');
const path = require('path');
const fs = require('fs');

// WorkBuddy 环境注入 ELECTRON_RUN_AS_NODE=1，会让 Electron 以纯 Node 模式启动
delete process.env.ELECTRON_RUN_AS_NODE;

const APP_NAME = 'SkillDock';
const IS_PACKED = app.isPackaged;
const APP_DIR = path.join(__dirname, 'app');
const VERSION_INFO = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(APP_DIR, 'VERSION.json'), 'utf8')); }
  catch (e) { return { version: '2.6.0', build: '' }; }
})();
const APP_VERSION = VERSION_INFO.version || '2.6.0';
const IS_MAC = process.platform === 'darwin';

// macOS 应用包位于 /Applications，不可写；数据落 ~/Library/Application Support/SkillDock
const USER_DATA = app.getPath('userData');
function resolveHome() {
  const env = process.env.SKILLDOCK_HOME;
  const candidates = [];
  if (env && fs.existsSync(env)) candidates.push(env);
  candidates.push(USER_DATA);
  for (const dir of candidates) {
    try {
      const t = path.join(dir, '.writetest');
      fs.mkdirSync(dir, { recursive: true });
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
const ICON = path.join(__dirname, 'assets', 'icon.icns');

let mainWindow = null;
let tray = null;
let backend = null;
let quitting = false;

// ---------------- 设置（与后端共用 data/settings.json） ----------------
const DEFAULT_SETTINGS = {
  theme: 'light',
  lang: '',
  defaultAgent: 'workbuddy',
  downloadDir: '',
  autoLaunch: false,
  minimizeToTray: true,
  startMinimized: false,
  autoScan: true,
  animations: true,
  soundNotify: false,
  checkUpdates: true,
  windowWidth: 1440,
  windowHeight: 900,
};
function loadSettings() {
  try { return Object.assign({}, DEFAULT_SETTINGS, JSON.parse(fs.readFileSync(SETTINGS_FILE, 'utf8'))); }
  catch (e) { return Object.assign({}, DEFAULT_SETTINGS); }
}
function saveSettings(patch) {
  const next = Object.assign(loadSettings(), patch || {});
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(SETTINGS_FILE, JSON.stringify(next, null, 2), 'utf8');
  return next;
}
let settings = loadSettings();

function log(msg) {
  try {
    fs.mkdirSync(DATA_DIR, { recursive: true });
    fs.appendFileSync(path.join(DATA_DIR, 'desktop.log'), '[' + new Date().toISOString() + '] ' + msg + '\n');
  } catch (e) { /* ignore */ }
}

// ---------------- 窗口 ----------------
function createWindow() {
  const win = new BrowserWindow({
    width: settings.windowWidth || 1440,
    height: settings.windowHeight || 900,
    minWidth: 1024, minHeight: 680,
    title: APP_NAME,
    backgroundColor: '#F5F6FF',
    show: !settings.startMinimized,
    titleBarStyle: 'default',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
      spellcheck: false,
    },
  });
  mainWindow = win;
  const initialView = process.env.SKILLDOCK_VIEW || '';
  win.loadURL(backend.url + (initialView ? '#' + initialView : ''));

  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('http://127.0.0.1:')) return { action: 'allow' };
    shell.openExternal(url);
    return { action: 'deny' };
  });

  // macOS 习惯：点击关闭只隐藏窗口，应用继续留在 Dock / 菜单栏
  win.on('close', (e) => {
    if (quitting) return;
    if (settings.minimizeToTray) {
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
function showWindow() {
  if (mainWindow) {
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.show();
    mainWindow.focus();
  } else createWindow();
}

// ---------------- 菜单栏与托盘 ----------------
function buildMenu() {
  const template = [
    {
      label: APP_NAME,
      submenu: [
        { label: `关于 ${APP_NAME}`, click: () => dialog.showMessageBox(mainWindow, {
          type: 'info', title: APP_NAME,
          message: `${APP_NAME} v${APP_VERSION}`,
          detail: '本地 Skill 控制台 · macOS ARM64\nDesign by 沐风Design\n所有数据仅保存在本机。',
          buttons: ['确定'],
        }) },
        { type: 'separator' },
        { label: '隐藏 SkillDock', accelerator: 'Cmd+H', role: 'hide' },
        { label: '隐藏其他', accelerator: 'Cmd+Alt+H', role: 'hideOthers' },
        { label: '显示全部', role: 'unhide' },
        { type: 'separator' },
        { label: `退出 ${APP_NAME}`, accelerator: 'Cmd+Q', click: () => quitApp() },
      ],
    },
    {
      label: '文件',
      submenu: [
        { label: '关闭窗口', accelerator: 'Cmd+W', click: () => {
          if (mainWindow) mainWindow.hide();
        } },
      ],
    },
    {
      label: '编辑',
      submenu: [
        { role: 'undo', label: '撤销' }, { role: 'redo', label: '重做' },
        { type: 'separator' },
        { role: 'cut', label: '剪切' }, { role: 'copy', label: '复制' },
        { role: 'paste', label: '粘贴' }, { role: 'selectAll', label: '全选' },
      ],
    },
    {
      label: '视图',
      submenu: [
        { label: '重新加载', accelerator: 'Cmd+R', click: () => mainWindow && mainWindow.reload() },
        { label: '切换开发者工具', accelerator: 'Alt+Cmd+I', role: 'toggleDevTools' },
      ],
    },
    {
      label: '窗口',
      submenu: [
        { label: '最小化', accelerator: 'Cmd+M', role: 'minimize' },
        { label: '前置全部窗口', role: 'front' },
      ],
    },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

function createTray() {
  if (!fs.existsSync(ICON)) return;
  try {
    const img = nativeImage.createFromPath(ICON).resize({ width: 18, height: 18 });
    img.setTemplateImage(true); // 跟随 macOS 菜单栏明暗主题自动变色
    tray = new Tray(img);
    tray.setToolTip(`${APP_NAME} v${APP_VERSION}`);
    tray.setContextMenu(Menu.buildFromTemplate([
      { label: `打开 ${APP_NAME}`, click: showWindow },
      { type: 'separator' },
      { label: '退出', click: () => quitApp() },
    ]));
    tray.on('click', showWindow);
  } catch (e) { log('tray failed: ' + e.message); }
}

function quitApp() {
  if (quitting) return;
  quitting = true;
  if (tray) { try { tray.destroy(); } catch (e) {} tray = null; }
  if (backend) { try { backend.close(); } catch (e) {} }
  app.quit();
}

// ---------------- 开机自启（macOS 登录项） ----------------
function setAutoLaunch(enabled) {
  if (!IS_MAC) return { ok: false, error: '仅 macOS 支持' };
  try {
    app.setLoginItemSettings({ openAtLogin: !!enabled, openAsHidden: false });
    return { ok: true };
  } catch (e) { return { ok: false, error: e.message }; }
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
    arch: process.arch,
  }));
  ipcMain.handle('desktop:getSettings', () => loadSettings());
  ipcMain.handle('desktop:setSettings', (e, patch) => {
    const old = loadSettings();
    const next = saveSettings(patch);
    settings = next;
    if (patch && 'autoLaunch' in patch) setAutoLaunch(!!patch.autoLaunch);
    if (patch && 'theme' in patch && mainWindow) mainWindow.webContents.send('desktop:theme', patch.theme);
    return { ok: true, data: next, old };
  });
  ipcMain.handle('desktop:openPath', async (e, p) => {
    try {
      if (!p) return { ok: false, error: '路径为空' };
      const abs = path.isAbsolute(p) ? p : path.join(HOME_DIR, p);
      const err = await shell.openPath(abs);
      return err ? { ok: false, error: err } : { ok: true };
    } catch (err) { return { ok: false, error: err.message }; }
  });
  ipcMain.handle('desktop:selectDir', async () => {
    const r = await dialog.showOpenDialog(mainWindow, { properties: ['openDirectory'] });
    return r.canceled ? { ok: false } : { ok: true, path: r.filePaths[0] };
  });
  ipcMain.handle('desktop:quit', () => { setImmediate(quitApp); return { ok: true }; });
  ipcMain.handle('desktop:restart', () => { app.relaunch(); setImmediate(quitApp); return { ok: true }; });
  ipcMain.handle('desktop:windowMinimize', () => { if (mainWindow) mainWindow.minimize(); return { ok: true }; });
  ipcMain.handle('desktop:windowMaximize', () => {
    if (mainWindow) { mainWindow.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize(); }
    return { ok: true };
  });
  ipcMain.handle('desktop:windowClose', () => { if (mainWindow) mainWindow.hide(); return { ok: true }; });
}

// ---------------- 启动 ----------------
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', showWindow);
  app.on('activate', () => { if (mainWindow === null || !mainWindow.isVisible()) showWindow(); });

  app.whenReady().then(async () => {
    log(`=== SkillDock macOS ${APP_VERSION} (${process.arch}) starting ===`);
    try {
      buildMenu();
      const backendMod = require('./backend');
      backend = await backendMod.start({
        port: 0,
        homeDir: HOME_DIR,
        appDir: APP_DIR,
        version: APP_VERSION,
        build: VERSION_INFO.build || '',
        onQuit: quitApp,
      });
      log('backend ready at ' + backend.url + ' home=' + HOME_DIR);
      if (settings.autoLaunch) setAutoLaunch(true);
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

  app.on('window-all-closed', () => {
    // macOS 标准：关闭所有窗口后应用保留在 Dock，Cmd+Q 才退出
    if (!quitting && !IS_MAC) quitApp();
  });
  app.on('before-quit', () => { quitting = true; });
}
