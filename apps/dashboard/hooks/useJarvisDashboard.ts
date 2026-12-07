'use client';

import { useCallback, useEffect, useState } from 'react';
import { dashboardApi, WS_URL } from '../services/api';
import type { AgentState, SystemHealth, TaskItem, WsEvent } from '../types/jarvis';

export function useJarvisDashboard() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [events, setEvents] = useState<WsEvent[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const [agentState, setAgentState] = useState<AgentState>('idle');

  const refresh = useCallback(async () => {
    try {
      const [h, t] = await Promise.all([dashboardApi.getHealth(), dashboardApi.listTasks()]);
      setHealth(h);
      setTasks(t);
    } catch {
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [refresh]);

  useEffect(() => {
    let closed = false;
    let ws: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (closed) return;
      ws = new WebSocket(WS_URL);
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => {
        setWsConnected(false);
        if (!closed) timer = setTimeout(connect, 2500);
      };
      ws.onmessage = (e) => {
        try {
          const ev = JSON.parse(e.data) as WsEvent;
          setEvents((prev) => [ev, ...prev].slice(0, 50));
          if (ev.event === 'voice_listening') setAgentState('listening');
          else if (ev.event === 'agent_thinking') setAgentState('thinking');
          else if (ev.event === 'tool_started' || ev.event === 'task_started') {
            setAgentState('executing');
            refresh();
          } else if (ev.event === 'confirmation_required') {
            setAgentState('awaiting_confirmation');
            refresh();
          } else if (ev.event === 'task_completed' || ev.event === 'task_cancelled' || ev.event === 'emergency_stop') {
            setAgentState('idle');
            refresh();
          }
        } catch {
          // ignore
        }
      };
    };

    connect();
    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
      ws?.close();
    };
  }, [refresh]);

  return { health, tasks, events, wsConnected, agentState, setAgentState, refresh };
}
