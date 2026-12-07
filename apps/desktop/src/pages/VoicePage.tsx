import React, { useEffect, useState } from 'react';
import { Download, Mic, MicOff, Radio, Square, Volume2, VolumeX } from 'lucide-react';
import { jarvisApi } from '../services/api';

export const VoicePage: React.FC = () => {
  const [status, setStatus] = useState<Record<string, any> | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [wakePhraseInput, setWakePhraseInput] = useState('hey raj');
  const [testPhrase, setTestPhrase] = useState('Hey Santosh, main Raj hoon.');

  const load = async () => {
    try {
      const data = await jarvisApi.getVoiceStatus();
      setStatus(data);
      if (data?.settings?.wake_word_phrase) {
        setWakePhraseInput((prev) => prev || data.settings.wake_word_phrase);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    load();
    const id = setInterval(load, 2000);
    return () => clearInterval(id);
  }, []);

  const settings = status?.settings || {};
  const listener = status?.listener || {};
  const whisperModels = (status?.whisper_models || []) as Array<Record<string, any>>;
  const ttsVoices = (status?.tts?.voices || []) as Array<Record<string, any>>;

  const handleDownload = async (kind: string, modelId: string) => {
    setFeedback(`Downloading ${kind} model '${modelId}'...`);
    const res = await jarvisApi.downloadVoiceModel(kind, modelId, true);
    setFeedback(res.ok ? res.message || 'Downloaded successfully.' : res.error || 'Download failed.');
    load();
  };

  return (
    <div className="space-y-5">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5">
        <h2 className="text-base font-semibold text-white mb-1">Voice Assistant & Wake-Word Engine</h2>
        <p className="text-xs text-slate-400 mb-4">
          Local faster-whisper STT, openWakeWord (&ldquo;Hey Jarvis&rdquo;), and Piper TTS. Models download only with explicit consent.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          <button
            onClick={async () => {
              if (listener.listening_ptt) {
                const res = await jarvisApi.stopPtt();
                setFeedback(res.ok ? `Transcribed: "${res.text}"` : res.error || 'Stopped');
              } else {
                const res = await jarvisApi.startPtt();
                setFeedback(res.ok ? 'Recording (auto-stops after 18s max)...' : res.error || 'Failed');
              }
              load();
            }}
            className={`p-3.5 rounded-xl border flex items-center justify-center gap-2 text-sm font-medium ${
              listener.listening_ptt
                ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                : 'bg-[#090B12] border-[#1F2942] text-slate-200 hover:border-blue-500/40'
            }`}
          >
            {listener.listening_ptt ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4 text-blue-400" />}
            {listener.listening_ptt ? 'Stop & Transcribe' : 'Push-to-Talk'}
          </button>

          <button
            onClick={async () => {
              const res = listener.wake_word_active
                ? await jarvisApi.stopWakeWord()
                : await jarvisApi.startWakeWord(wakePhraseInput);
              if ('error' in res && typeof res.error === 'string') setFeedback(res.error);
              else if ('greeting' in res && res.greeting) setFeedback(`Wake Word Active (${wakePhraseInput}) -> Replies: "${res.greeting}"`);
              load();
            }}
            className={`p-3.5 rounded-xl border flex items-center justify-center gap-2 text-sm font-medium ${
              listener.wake_word_active
                ? 'bg-emerald-500/20 border-emerald-400 text-emerald-200'
                : 'bg-[#090B12] border-[#1F2942] text-slate-200 hover:border-violet-500/40'
            }`}
          >
            <Radio className="h-4 w-4 text-violet-400" />
            {listener.wake_word_active ? `Stop (${listener.wake_phrase || wakePhraseInput})` : `Enable "${wakePhraseInput}"`}
          </button>

          <button
            onClick={async () => {
              await jarvisApi.toggleMute(!settings.muted);
              load();
            }}
            className={`p-3.5 rounded-xl border flex items-center justify-center gap-2 text-sm font-medium ${
              settings.muted
                ? 'bg-rose-500/20 border-rose-400 text-rose-200'
                : 'bg-[#090B12] border-[#1F2942] text-slate-200'
            }`}
          >
            {settings.muted ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4 text-emerald-400" />}
            {settings.muted ? 'Microphone Muted' : 'Mute Microphone'}
          </button>
        </div>

        {/* Custom Wake Phrase */}
        <div className="mb-4 p-3 rounded-xl bg-[#090B12] border border-[#1F2942] flex flex-wrap items-center gap-2 text-xs">
          <span className="text-slate-400">Wake Phrase:</span>
          <input
            value={wakePhraseInput}
            onChange={(e) => setWakePhraseInput(e.target.value)}
            placeholder="hey raj"
            className="flex-1 min-w-[160px] bg-[#111522] border border-[#1F2942] rounded-lg px-3 py-1.5 text-white"
          />
          <button
            onClick={() => {
              setWakePhraseInput('hey raj');
              jarvisApi.updateVoiceSettings({ wake_word_phrase: 'hey raj' }).then(() => {
                setFeedback('Wake phrase saved as "hey raj".');
                load();
              });
            }}
            className="px-3 py-1.5 rounded-lg bg-blue-600/20 border border-blue-500/30 text-blue-300"
          >
            Use &ldquo;Hey Raj&rdquo;
          </button>
          <button
            onClick={() => {
              setWakePhraseInput('hey jarvis');
              jarvisApi.updateVoiceSettings({ wake_word_phrase: 'hey jarvis' }).then(() => {
                setFeedback('Wake phrase saved as "hey jarvis".');
                load();
              });
            }}
            className="px-3 py-1.5 rounded-lg bg-violet-600/20 border border-violet-500/30 text-violet-300"
          >
            Use &ldquo;Hey Jarvis&rdquo;
          </button>
        </div>

        {/* Input level bar */}
        <div className="mb-4">
          <div className="flex justify-between text-xs text-slate-400 mb-1">
            <span>Input Volume Level</span>
            <span>{Math.round((listener.input_level || 0) * 100)}%</span>
          </div>
          <div className="h-2 rounded-full bg-[#090B12] border border-[#1F2942] overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-cyan-400 to-blue-500 transition-all duration-150"
              style={{ width: `${Math.min(100, (listener.input_level || 0) * 400)}%` }}
            />
          </div>
        </div>

        {/* Language & Speed Controls */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div>
            <label className="text-slate-400 block mb-1">Recognition Language</label>
            <select
              value={settings.stt_language || 'auto'}
              onChange={(e) => jarvisApi.updateVoiceSettings({ stt_language: e.target.value }).then(load)}
              className="w-full bg-[#090B12] border border-[#1F2942] rounded-lg px-3 py-2 text-white"
            >
              <option value="auto">Auto Detect (Hindi + English)</option>
              <option value="en">English</option>
              <option value="hi">Hindi</option>
            </select>
          </div>
          <div>
            <label className="text-slate-400 block mb-1">Speech Speed ({settings.tts_speed || 1.0}x)</label>
            <input
              type="range"
              min="0.7"
              max="1.4"
              step="0.1"
              value={settings.tts_speed || 1.0}
              onChange={(e) =>
                jarvisApi.updateVoiceSettings({ tts_speed: parseFloat(e.target.value) }).then(load)
              }
              className="w-full"
            />
          </div>
          <div>
            <label className="text-slate-400 block mb-1">Voice Volume ({Math.round((settings.tts_volume || 0.9) * 100)}%)</label>
            <input
              type="range"
              min="0.1"
              max="1.0"
              step="0.1"
              value={settings.tts_volume || 0.9}
              onChange={(e) =>
                jarvisApi.updateVoiceSettings({ tts_volume: parseFloat(e.target.value) }).then(load)
              }
              className="w-full"
            />
          </div>
        </div>

        {/* Test TTS */}
        <div className="mt-4 flex gap-2">
          <input
            value={testPhrase}
            onChange={(e) => setTestPhrase(e.target.value)}
            className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-xs text-white"
          />
          <button
            onClick={async () => {
              const res = await jarvisApi.speakText(testPhrase, settings.stt_language || 'en');
              setFeedback(res.ok ? res.note || 'Speaking via Piper TTS...' : res.error || 'TTS failed');
            }}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-xs text-white flex items-center gap-1.5"
          >
            <Volume2 className="h-3.5 w-3.5" /> Speak
          </button>
          <button
            onClick={() => jarvisApi.stopSpeaking()}
            className="px-3 py-2 rounded-xl bg-rose-600/20 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-1"
          >
            <VolumeX className="h-3.5 w-3.5" /> Stop
          </button>
        </div>

        {feedback && (
          <div className="mt-3 p-3 rounded-xl bg-[#090B12] border border-blue-500/30 text-xs text-blue-200">
            {feedback}
          </div>
        )}
      </div>

      {/* Model downloads with consent */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Whisper STT Models (Consent Required)</h3>
          <div className="space-y-2">
            {whisperModels.map((m) => (
              <div
                key={m.name}
                className="flex items-center justify-between p-2.5 rounded-lg bg-[#090B12] border border-[#1F2942] text-xs"
              >
                <div>
                  <div className="text-white font-medium">
                    {m.name} ({m.disk_mb} MB disk / {m.ram_mb} MB RAM)
                  </div>
                  <div className="text-slate-400">{m.recommended_for}</div>
                </div>
                {m.downloaded ? (
                  <button
                    onClick={() => jarvisApi.updateVoiceSettings({ stt_model: m.name }).then(load)}
                    className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                  >
                    {settings.stt_model === m.name ? 'Active' : 'Use'}
                  </button>
                ) : (
                  <button
                    onClick={() => handleDownload('whisper', m.name)}
                    className="px-2.5 py-1 rounded bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 border border-blue-500/30 flex items-center gap-1"
                  >
                    <Download className="h-3 w-3" /> Download
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Piper TTS & Wake Word Models</h3>
          <div className="space-y-2">
            {ttsVoices.map((v) => (
              <div
                key={v.id}
                className="flex items-center justify-between p-2.5 rounded-lg bg-[#090B12] border border-[#1F2942] text-xs"
              >
                <div>
                  <div className="text-white font-medium">{v.name}</div>
                  <div className="text-slate-400">Size: ~{v.disk_mb} MB • Language: {v.language}</div>
                </div>
                {v.downloaded ? (
                  <button
                    onClick={() => jarvisApi.updateVoiceSettings({ tts_voice: v.id }).then(load)}
                    className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                  >
                    {settings.tts_voice === v.id ? 'Active' : 'Select'}
                  </button>
                ) : (
                  <button
                    onClick={() => handleDownload('piper', v.id)}
                    className="px-2.5 py-1 rounded bg-blue-600/20 text-blue-300 border border-blue-500/30 flex items-center gap-1"
                  >
                    <Download className="h-3 w-3" /> Download
                  </button>
                )}
              </div>
            ))}
            <div className="flex items-center justify-between p-2.5 rounded-lg bg-[#090B12] border border-[#1F2942] text-xs">
              <div>
                <div className="text-white font-medium">openWakeWord (&ldquo;Hey Jarvis&rdquo;)</div>
                <div className="text-slate-400">Local ONNX wake-word detector (~15 MB)</div>
              </div>
              {listener.wake_word_models_downloaded ? (
                <span className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300">Ready</span>
              ) : (
                <button
                  onClick={() => handleDownload('wakeword', 'hey_jarvis')}
                  className="px-2.5 py-1 rounded bg-violet-600/20 text-violet-300 border border-violet-500/30 flex items-center gap-1"
                >
                  <Download className="h-3 w-3" /> Download
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
