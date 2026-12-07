import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('jarvisDesktop', {
  openExternal: (url: string) => ipcRenderer.invoke('jarvis:open-external', url),
  getAppInfo: () => ipcRenderer.invoke('jarvis:app-info'),
  onEmergencyStop: (cb: () => void) => {
    const handler = () => cb();
    ipcRenderer.on('jarvis:emergency-stop-triggered', handler);
    return () => ipcRenderer.removeListener('jarvis:emergency-stop-triggered', handler);
  },
});
