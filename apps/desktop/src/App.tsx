import React, { useEffect, useState } from 'react';
import { RightStatusPanel } from './components/RightStatusPanel';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { useJarvisLive } from './hooks/useJarvisLive';
import { BrowserPage } from './pages/BrowserPage';
import { ChatPage } from './pages/ChatPage';
import { DashboardPage } from './pages/DashboardPage';
import { DesktopPage } from './pages/DesktopPage';
import { HistoryPage } from './pages/HistoryPage';
import { PermissionsPage } from './pages/PermissionsPage';
import { ProjectsPage } from './pages/ProjectsPage';
import { SettingsPage } from './pages/SettingsPage';
import { TasksPage } from './pages/TasksPage';
import { VoicePage } from './pages/VoicePage';
import { jarvisApi } from './services/api';
import type { ScreenId } from './types/jarvis';

export function App() {
  const [screen, setScreen] = useState<ScreenId>('dashboard');
  const { agentState, setAgentState, health, tasks, events, wsConnected, refreshAll } =
    useJarvisLive();

  useEffect(() => {
    const win = window as unknown as {
      jarvisDesktop?: { onEmergencyStop?: (cb: () => void) => () => void };
    };
    if (win.jarvisDesktop?.onEmergencyStop) {
      return win.jarvisDesktop.onEmergencyStop(() => {
        setAgentState('idle');
        refreshAll();
      });
    }
  }, [refreshAll, setAgentState]);

  const handleEmergencyStop = async () => {
    await jarvisApi.emergencyStop();
    setAgentState('idle');
    refreshAll();
  };

  const activeTask =
    tasks.find((t) => ['running', 'awaiting_confirmation', 'paused'].includes(t.status)) ||
    tasks[0] ||
    null;

  const pendingConfirmations = tasks.filter((t) => t.status === 'awaiting_confirmation').length;

  return (
    <div className="min-h-screen h-screen flex bg-[#090B12] text-slate-100 overflow-hidden">
      <Sidebar
        activeScreen={screen}
        onSelect={setScreen}
        onEmergencyStop={handleEmergencyStop}
        pendingConfirmations={pendingConfirmations}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <TopBar health={health} wsConnected={wsConnected} />

        <div className="flex-1 flex min-h-0">
          <main className="flex-1 overflow-y-auto p-6">
            {screen === 'dashboard' && (
              <DashboardPage
                agentState={agentState}
                setAgentState={setAgentState}
                tasks={tasks}
                onRefresh={refreshAll}
              />
            )}
            {screen === 'chat' && <ChatPage onRefresh={refreshAll} />}
            {screen === 'voice' && <VoicePage />}
            {screen === 'browser' && <BrowserPage />}
            {screen === 'desktop' && <DesktopPage />}
            {screen === 'tasks' && <TasksPage tasks={tasks} onRefresh={refreshAll} />}
            {screen === 'projects' && <ProjectsPage />}
            {screen === 'history' && <HistoryPage />}
            {screen === 'permissions' && <PermissionsPage />}
            {screen === 'settings' && <SettingsPage onRefresh={refreshAll} />}
          </main>

          <RightStatusPanel health={health} activeTask={activeTask} events={events} />
        </div>
      </div>
    </div>
  );
}

export default App;
