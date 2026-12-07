import { useCallback, useEffect, useRef, useState } from 'react';
import { jarvisApi, WS_URL } from '../services/api';
import type { JarvisAgentState, SystemHealth, TaskItem, WsEvent } from '../types/jarvis';

export function useJarvisLive() {
  const [agentState, setAgentState] = useState<JarvisAgentState>('idle');
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [events, setEvents] = useState<WsEvent[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  const refreshAll = useCallback(async () => {
    try {
      const [h, t] = await Promise.all([jarvisApi.getHealth(), jarvisApi.listTasks()]);
      setHealth(h);
      setTasks(t);
    } catch {
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    refreshAll();
    const timer = setInterval(refreshAll, 5000);
    return () => clearInterval(timer);
  }, [refreshAll]);

  useEffect(() => {
    let cancelled = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (cancelled) return;
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => {
        setWsConnected(false);
        if (!cancelled) {
          reconnectTimer = setTimeout(connect, 2500);
        }
      };
      ws.onerror = () => setWsConnected(false);

      ws.onmessage = (msg) => {
        try {
          const ev = JSON.parse(msg.data) as WsEvent;
          setEvents((prev) => [ev, ...prev].slice(0, 40));
          switch (ev.event) {
            case 'voice_listening':
              setAgentState('listening');
              break;
            case 'agent_thinking':
              setAgentState('thinking');
              break;
            case 'task_started':
            case 'tool_started':
            case 'task_progress':
              setAgentState('executing');
              refreshAll();
              break;
            case 'confirmation_required':
              setAgentState('awaiting_confirmation');
              refreshAll();
              break;
            case 'agent_speaking':
              setAgentState('speaking');
              break;
            case 'task_completed':
            case 'task_cancelled':
            case 'emergency_stop':
              setAgentState('idle');
              refreshAll();
              break;
            case 'tool_failed':
              setAgentState('error');
              refreshAll();
              break;
          }
        } catch {
          // ignore malformed WS frames
        }
      };
    };

    connect();
    return () => {
      cancelled = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [refreshAll]);

  return {
    agentState,
    setAgentState,
    health,
    tasks,
    events,
    wsConnected,
    refreshAll,
  };
}
