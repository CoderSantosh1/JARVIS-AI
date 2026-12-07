import React from 'react';
import { motion } from 'framer-motion';
import { Mic, MicOff, Sparkles, Terminal, Volume2 } from 'lucide-react';
import type { JarvisAgentState } from '../types/jarvis';

interface VoiceOrbProps {
  state: JarvisAgentState;
  inputLevel?: number;
  listeningPtt: boolean;
  wakeWordActive: boolean;
  muted: boolean;
  onTogglePtt: () => void;
}

const STATE_CONFIG: Record<
  JarvisAgentState,
  { label: string; ringColor: string; glow: string }
> = {
  idle: {
    label: 'STANDBY — READY',
    ringColor: 'from-blue-500/40 via-cyan-400/20 to-violet-500/40',
    glow: 'shadow-blue-500/20',
  },
  listening: {
    label: 'LISTENING',
    ringColor: 'from-cyan-400 via-blue-500 to-violet-500',
    glow: 'shadow-cyan-400/40',
  },
  thinking: {
    label: 'THINKING & PLANNING',
    ringColor: 'from-violet-500 via-purple-400 to-blue-500',
    glow: 'shadow-violet-500/40',
  },
  executing: {
    label: 'EXECUTING TOOLS',
    ringColor: 'from-blue-500 via-emerald-400 to-cyan-500',
    glow: 'shadow-emerald-400/30',
  },
  speaking: {
    label: 'SPEAKING',
    ringColor: 'from-blue-400 via-indigo-400 to-violet-500',
    glow: 'shadow-indigo-500/40',
  },
  awaiting_confirmation: {
    label: 'CONFIRMATION REQUIRED',
    ringColor: 'from-amber-400 via-orange-500 to-rose-500',
    glow: 'shadow-amber-500/40',
  },
  error: {
    label: 'ACTION ATTENTION',
    ringColor: 'from-rose-500 via-red-500 to-amber-500',
    glow: 'shadow-rose-500/30',
  },
};

export const VoiceOrb: React.FC<VoiceOrbProps> = ({
  state,
  inputLevel = 0,
  listeningPtt,
  wakeWordActive,
  muted,
  onTogglePtt,
}) => {
  const cfg = STATE_CONFIG[state];
  const dynamicScale = listeningPtt ? 1 + Math.min(inputLevel * 2.5, 0.22) : 1;

  return (
    <div className="flex flex-col items-center justify-center py-4 select-none">
      <div className="relative flex items-center justify-center w-56 h-56">
        {/* Outer rotating halo */}
        <motion.div
          animate={{
            rotate: state === 'idle' ? 360 : 360,
            scale: state === 'listening' ? [1, 1.07, 1] : state === 'thinking' ? [1, 1.04, 1] : 1,
          }}
          transition={{
            rotate: { duration: state === 'thinking' ? 4 : 14, repeat: Infinity, ease: 'linear' },
            scale: { duration: 1.5, repeat: Infinity, ease: 'easeInOut' },
          }}
          className={`absolute inset-0 rounded-full bg-gradient-to-tr ${cfg.ringColor} opacity-25 blur-xl`}
        />

        {/* Middle orbital ring */}
        <motion.div
          animate={{ rotate: -360 }}
          transition={{ duration: 18, repeat: Infinity, ease: 'linear' }}
          className="absolute inset-3 rounded-full border border-blue-400/30 border-dashed"
        />

        {/* Core interactive orb */}
        <motion.button
          onClick={onTogglePtt}
          animate={{ scale: dynamicScale }}
          whileHover={{ scale: 1.04 }}
          whileTap={{ scale: 0.96 }}
          className={`relative z-10 w-36 h-36 rounded-full bg-[#111522] border border-blue-400/40 flex flex-col items-center justify-center shadow-2xl ${cfg.glow} transition-colors`}
        >
          <div
            className={`absolute inset-1.5 rounded-full bg-gradient-to-br ${cfg.ringColor} opacity-20`}
          />
          {muted ? (
            <MicOff className="h-9 w-9 text-rose-400 mb-1" />
          ) : state === 'speaking' ? (
            <Volume2 className="h-9 w-9 text-indigo-300 mb-1 animate-pulse" />
          ) : state === 'executing' ? (
            <Terminal className="h-9 w-9 text-emerald-300 mb-1 animate-pulse" />
          ) : state === 'thinking' ? (
            <Sparkles className="h-9 w-9 text-violet-300 mb-1 animate-spin" />
          ) : (
            <Mic
              className={`h-9 w-9 mb-1 ${
                listeningPtt ? 'text-cyan-300 animate-pulse' : 'text-blue-400'
              }`}
            />
          )}
          <span className="text-[11px] font-semibold tracking-wider text-slate-200">
            {listeningPtt ? 'STOP MIC' : 'PUSH TO TALK'}
          </span>
        </motion.button>
      </div>

      <div className="mt-3 flex items-center gap-2">
        <span className="px-3 py-1 rounded-full text-[11px] font-semibold tracking-widest bg-[#111522] border border-[#1F2942] text-blue-300">
          {cfg.label}
        </span>
        <span
          className={`px-2.5 py-1 rounded-full text-[11px] border ${
            wakeWordActive
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-slate-800/60 border-slate-700 text-slate-400'
          }`}
        >
          Wake Word: {wakeWordActive ? 'Hey Jarvis ON' : 'Standby'}
        </span>
      </div>
    </div>
  );
};
