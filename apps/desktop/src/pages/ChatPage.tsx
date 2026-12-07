import React, { useEffect, useState } from 'react';
import { Check, Send, Volume2, X } from 'lucide-react';
import { jarvisApi } from '../services/api';
import type { ChatMessage, TaskItem } from '../types/jarvis';

interface ChatPageProps {
  onRefresh: () => void;
}

export const ChatPage: React.FC<ChatPageProps> = ({ onRefresh }) => {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pendingTask, setPendingTask] = useState<TaskItem | null>(null);
  const [input, setInput] = useState('');
  const [speakReply, setSpeakReply] = useState(false);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!conversationId) return;
    jarvisApi.getConversation(conversationId).then(setMessages).catch(() => {});
  }, [conversationId]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    setSending(true);
    try {
      const res = await jarvisApi.sendChat(input.trim(), conversationId, speakReply);
      setConversationId(res.conversation_id);
      const msgs = await jarvisApi.getConversation(res.conversation_id);
      setMessages(msgs);
      if (res.task && res.task.status === 'awaiting_confirmation') {
        setPendingTask(res.task);
      } else {
        setPendingTask(null);
      }
      setInput('');
      onRefresh();
    } finally {
      setSending(false);
    }
  };

  const handleConfirm = async (approved: boolean) => {
    if (!pendingTask) return;
    const updated = await jarvisApi.confirmTask(pendingTask.id, approved);
    setPendingTask(updated.status === 'awaiting_confirmation' ? updated : null);
    if (conversationId) {
      setMessages(await jarvisApi.getConversation(conversationId));
    }
    onRefresh();
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] rounded-2xl bg-[#111522] border border-[#1F2942] overflow-hidden">
      <div className="px-5 py-3.5 border-b border-[#1F2942] flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-white">AI Assistant (Hindi / English / Hinglish)</h2>
          <p className="text-xs text-slate-400">
            Natural language planner with verified tool execution
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={speakReply}
              onChange={(e) => setSpeakReply(e.target.checked)}
              className="rounded border-slate-600 bg-slate-900"
            />
            <Volume2 className="h-3.5 w-3.5 text-blue-400" />
            Voice Reply
          </label>
          <button
            onClick={() => {
              setConversationId(null);
              setMessages([]);
              setPendingTask(null);
            }}
            className="text-xs px-3 py-1.5 rounded-lg bg-[#090B12] border border-[#1F2942] text-slate-300 hover:border-blue-500/40"
          >
            New Chat
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-3">
        {messages.length === 0 && (
          <div className="text-center py-16 text-slate-500 text-sm">
            Try: &ldquo;Hey Jarvis, Chrome kholo aur Google open karo&rdquo; or &ldquo;Screenshot dikhao&rdquo;
          </div>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[78%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${
                m.role === 'user'
                  ? 'bg-gradient-to-r from-blue-600 to-violet-600 text-white'
                  : 'bg-[#090B12] border border-[#1F2942] text-slate-200'
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}

        {pendingTask && (
          <div className="rounded-xl bg-amber-500/10 border border-amber-500/40 p-4 flex items-center justify-between gap-4">
            <div className="text-xs text-amber-200">
              <div className="font-semibold mb-1">Confirmation Required</div>
              <div>
                Action: {pendingTask.steps[pendingTask.current_step]?.tool_name} —{' '}
                {JSON.stringify(pendingTask.steps[pendingTask.current_step]?.arguments)}
              </div>
            </div>
            <div className="flex gap-2 shrink-0">
              <button
                onClick={() => handleConfirm(true)}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs flex items-center gap-1"
              >
                <Check className="h-3.5 w-3.5" /> Approve
              </button>
              <button
                onClick={() => handleConfirm(false)}
                className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs flex items-center gap-1"
              >
                <X className="h-3.5 w-3.5" /> Deny
              </button>
            </div>
          </div>
        )}
      </div>

      <form onSubmit={handleSend} className="p-4 border-t border-[#1F2942] flex gap-2 bg-[#0B0E17]">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Message JARVIS..."
          className="flex-1 bg-[#111522] border border-[#1F2942] focus:border-blue-500 rounded-xl px-4 py-2.5 text-sm text-white outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white text-sm font-medium flex items-center gap-1.5"
        >
          <Send className="h-4 w-4" />
          Send
        </button>
      </form>
    </div>
  );
};
