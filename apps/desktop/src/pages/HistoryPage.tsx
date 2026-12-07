import React, { useEffect, useState } from 'react';
import { History, Trash2 } from 'lucide-react';
import { jarvisApi } from '../services/api';
import type { ChatMessage, ConversationSummary } from '../types/jarvis';

export const HistoryPage: React.FC = () => {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const load = async () => {
    const list = await jarvisApi.listConversations();
    setConversations(list);
    if (!activeId && list.length > 0) setActiveId(list[0].id);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    jarvisApi.getConversation(activeId).then(setMessages).catch(() => {});
  }, [activeId]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[calc(100vh-8rem)]">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4 flex flex-col">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <History className="h-4 w-4 text-blue-400" />
            Conversations
          </h2>
          {conversations.length > 0 && (
            <button
              onClick={() => jarvisApi.clearConversations().then(() => { setActiveId(null); load(); })}
              className="text-[11px] text-rose-400 hover:text-rose-300"
            >
              Clear All
            </button>
          )}
        </div>
        <div className="flex-1 overflow-y-auto space-y-2">
          {conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => setActiveId(c.id)}
              className={`p-3 rounded-xl border cursor-pointer flex items-center justify-between ${
                activeId === c.id
                  ? 'bg-blue-600/15 border-blue-500/40'
                  : 'bg-[#090B12] border-[#1F2942]'
              }`}
            >
              <div className="min-w-0">
                <div className="text-xs font-medium text-white truncate">{c.title}</div>
                <div className="text-[10px] text-slate-500">
                  {c.message_count} messages • {new Date(c.updated_at).toLocaleString()}
                </div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  jarvisApi.deleteConversation(c.id).then(load);
                }}
                className="p-1 text-slate-500 hover:text-rose-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          {conversations.length === 0 && (
            <p className="text-xs text-slate-500">No conversation history stored.</p>
          )}
        </div>
      </div>

      <div className="lg:col-span-2 rounded-2xl bg-[#111522] border border-[#1F2942] p-5 overflow-y-auto space-y-3">
        {messages.map((m) => (
          <div key={m.id} className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] text-xs">
            <div className="flex justify-between text-[10px] text-slate-500 mb-1">
              <span className="uppercase font-semibold text-blue-400">{m.role}</span>
              <span>{new Date(m.created_at).toLocaleString()}</span>
            </div>
            <div className="text-slate-200 whitespace-pre-wrap">{m.content}</div>
          </div>
        ))}
        {messages.length === 0 && (
          <div className="text-xs text-slate-500 text-center py-16">
            Select a conversation to view full message history.
          </div>
        )}
      </div>
    </div>
  );
};
