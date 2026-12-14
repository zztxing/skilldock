/* SkillDock Desktop - 预加载桥接层
 * 以 contextIsolation 方式向页面暴露受控的桌面能力。
 */
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('skilldockDesktop', {
  meta: () => ipcRenderer.invoke('desktop:meta'),
  getSettings: () => ipcRenderer.invoke('desktop:getSettings'),
  setSettings: (patch) => ipcRenderer.invoke('desktop:setSettings', patch),
  openPath: (p) => ipcRenderer.invoke('desktop:openPath', p),
  selectDir: () => ipcRenderer.invoke('desktop:selectDir'),
  quit: () => ipcRenderer.invoke('desktop:quit'),
  restart: () => ipcRenderer.invoke('desktop:restart'),
  minimize: () => ipcRenderer.invoke('desktop:windowMinimize'),
  maximize: () => ipcRenderer.invoke('desktop:windowMaximize'),
  close: () => ipcRenderer.invoke('desktop:windowClose'),
  onTheme: (cb) => ipcRenderer.on('desktop:theme', (e, t) => cb && cb(t)),
  isDesktop: true,
});
