import { app, BrowserWindow, globalShortcut, ipcMain, shell } from 'electron';
import path from 'path';

let mainWindow: BrowserWindow | null = null;
const API_URL = process.env.VITE_API_URL || 'http://127.0.0.1:8000';

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: '#090B12',
    title: 'JARVIS AI — Personal Computer Assistant',
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  const devUrl = process.env.VITE_DEV_SERVER_URL || 'http://127.0.0.1:5173';
  if (!app.isPackaged) {
    mainWindow.loadURL(devUrl).catch(() => {
      mainWindow?.loadFile(path.join(__dirname, '../dist/index.html'));
    });
  } else {
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  createWindow();

  // Global Emergency Stop shortcut: Ctrl+Shift+X
  globalShortcut.register('CommandOrControl+Shift+X', async () => {
    try {
      await fetch(`${API_URL}/api/desktop/emergency-stop`, { method: 'POST' });
    } catch {
      // Backend might be offline
    }
    mainWindow?.webContents.send('jarvis:emergency-stop-triggered');
  });

  ipcMain.handle('jarvis:open-external', (_event, url: string) => {
    if (url.startsWith('http://') || url.startsWith('https://')) {
      return shell.openExternal(url);
    }
    return false;
  });

  ipcMain.handle('jarvis:app-info', () => ({
    platform: process.platform,
    electronVersion: process.versions.electron,
    isDesktop: true,
  }));
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
