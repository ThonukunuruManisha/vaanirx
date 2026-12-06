import { useState, useEffect } from 'react';
import {
  Mic,
  MicOff,
  Radio,
  Languages,
  Timer,
  ThermometerSnowflake,
  Sparkles,
  RotateCcw,
  WifiOff
} from 'lucide-react';
import VoiceOrb from './VoiceOrb';
import AudioOutputSelector from './AudioOutputSelector';
import { coldRoomNoise } from '../utils/audio';

/**
 * Left Panel: Field Edge Live Session (Screens A, B, C)
 * High-contrast dark-slate glove-friendly UI for cold-chain floor operators.
 */
const ROLE_LABELS = {
  admin:          'System Administrator',
  qa_lead:        'QA Lead',
  field_operator: 'Cold Room Associate',
  medical_rep:    'Medical Representative',
  safety_officer: 'Safety Officer',
};

// Extract city code from a location_id string: "LOC-HYD-01" → "HYD"
function cityCodeFromLocationId(locId = '') {
  const parts = locId.toUpperCase().split('-');
  return parts.length >= 2 && parts[0] === 'LOC' ? parts[1] : '';
}

export default function EdgeLiveSession({
  agentStatus,
  isConnected,
  isShiftActive,
  onToggleShift,
  onToggleColdRoomMode,
  language,
  firstAudioLatency,
  onSendText,
  onInterrupt,
  onResetDemo,
  isOnline = true,
  pendingOfflineCount = 0,
  currentUser = null,
  liveInventory = [],
  lastAction = null,
}) {
  const [isNoiseSimulated, setIsNoiseSimulated] = useState(false);
  const [langFlash, setLangFlash] = useState(false);

  // ── Active hub / batch / temp — derived from last voice action ──────────────
  const [activeBatch, setActiveBatch] = useState(null);
  // activeBatch shape: { batch_id, hub, temp }

  useEffect(() => {
    // Pick the most recent action that references a real batch (B-xxx)
    const batchId = lastAction?.batch_id;
    if (!batchId || !/^B-/i.test(batchId)) {
      // No real batch yet — derive hub from liveInventory or leave null
      if (liveInventory.length > 0) {
        const first = liveInventory[0];
        setActiveBatch(prev => prev ? prev : {
          batch_id: null,
          hub: first.city_code || first.hub || '—',
          temp: '2–8°C',
        });
      }
      return;
    }

    const role = currentUser?.role || 'field_operator';
    fetch(`/api/v2/batches/${batchId}?actor_role=${role}`)
      .then(r => r.ok ? r.json() : null)
      .then(batch => {
        if (!batch) return;
        const locId = batch.location_id || '';
        // Try city_code from location_id string first, then liveInventory lookup
        let hub = cityCodeFromLocationId(locId);
        if (!hub) {
          const inv = liveInventory.find(h => h.location_id === locId);
          hub = inv?.city_code || inv?.hub || locId || '—';
        }
        const temp = batch.storage_condition || '2–8°C';
        setActiveBatch({ batch_id: batchId, hub: hub.toUpperCase(), temp });
      })
      .catch(() => {});
  }, [lastAction, liveInventory, currentUser]);

  const toggleNoiseSimulation = () => {
    const next = !isNoiseSimulated;
    if (next) {
      coldRoomNoise.start();
    } else {
      coldRoomNoise.stop();
    }
    setIsNoiseSimulated(next);
    onToggleColdRoomMode?.(next);
  };

  useEffect(() => {
    return () => {
      coldRoomNoise.stop();
    };
  }, []);

  // Flash the language badge for 600ms whenever the detected language changes.
  // setTimeout defers setState out of the synchronous effect body.
  useEffect(() => {
    if (!language) return;
    let t1, t2;
    t1 = setTimeout(() => {
      setLangFlash(true);
      t2 = setTimeout(() => setLangFlash(false), 600);
    }, 0);
    return () => { clearTimeout(t1); clearTimeout(t2); };
  }, [language]);

  const sampleVoicePrompts = [
    {
      title: '1. Report Excursion (Telugu + EN)',
      subtitle: 'Batch B-2291 at 9.2°C for 45 mins',
      query: 'Aagu, idi insulin pen batch B-2291 Hyderabad hub lo undi. Current temperature 9.2 degrees Celsius for 45 minutes ga undi. SOP-QA-017 prakaram calculate chesi cheppandi.',
      langTag: 'Telugu + English'
    },
    {
      title: '2. Provide Voice PIN (4829)',
      subtitle: 'Authorizes WMS Hold & Deviation',
      query: 'Nenu approve chestunnanu, naa voice PIN 4829. Batch B-2291 ni hold chesi DEV-2026-0412 open cheyyandi.',
      langTag: 'Telugu + English'
    },
    {
      title: '3. Check Stock (Hindi)',
      subtitle: 'Lucknow cold-room inventory',
      query: 'Lucknow hub mein Insulin Glargine pens ka kitna stock available hai?',
      langTag: 'Hindi'
    },
    {
      title: '4. Pharmacovigilance (Tamil)',
      subtitle: 'Silent safety net: Patient rash',
      query: 'Oru patient-ku Insulin Glargine injection eduthavudane kai la severe skin rash vanthurukku nu MR sonnaaru.',
      langTag: 'Tamil'
    }
  ];

  return (
    <div className="flex flex-col h-full bg-slate-900 border-r border-slate-800 p-4 select-none justify-between overflow-y-auto w-full">
      {/* Header Info */}
      <div className="space-y-3">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400 font-bold shadow-lg shadow-cyan-950/50">
              <ThermometerSnowflake className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                  VaaniRx <span className="text-xs px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">FIELD EDGE</span>
                </h1>
              </div>
              <p className="text-xs text-slate-400">Cold-Chain & Warehouse Hands-Free Unit</p>
              {currentUser && (
                <div className="flex items-center gap-1.5 mt-1">
                  <span className="text-xs font-semibold text-white">{currentUser.full_name}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700 text-cyan-400 font-mono">
                    {ROLE_LABELS[currentUser.role] || currentUser.role}
                  </span>
                </div>
              )}
            </div>
          </div>

          <button
            onClick={onResetDemo}
            title="Reset Batch B-2291 and clear deviations for fresh demo"
            className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-mono transition-colors border border-slate-700 active:scale-95 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset Demo</span>
          </button>
        </div>

        {/* Offline Banner */}
        {!isOnline && (
          <div className="flex items-center space-x-2 px-3 py-2 rounded-xl bg-rose-950/60 border border-rose-700/60 text-rose-300 text-xs font-mono">
            <WifiOff className="w-4 h-4 flex-shrink-0 animate-pulse" />
            <span>
              Offline — actions queued locally
              {pendingOfflineCount > 0 && <strong className="ml-1 text-white">({pendingOfflineCount} pending)</strong>}
            </span>
          </div>
        )}

        {/* Live Status Indicators Bar */}
        <div className="grid grid-cols-2 gap-2">
          {/* Language Auto-Detect Badge */}
          <div className={`bg-slate-950/70 border rounded-xl p-3 flex items-center space-x-3 shadow-inner transition-colors duration-300 ${langFlash ? 'border-indigo-400 bg-indigo-500/10' : 'border-slate-800'}`}>
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors duration-300 ${langFlash ? 'bg-indigo-500/30 border border-indigo-400 text-indigo-200' : 'bg-indigo-500/10 border border-indigo-500/30 text-indigo-400'}`}>
              <Languages className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400 font-mono font-medium">Auto-Detect</div>
              <div className={`text-xs font-semibold flex items-center gap-1.5 transition-colors duration-300 ${langFlash ? 'text-indigo-100' : 'text-indigo-300'}`}>
                <span className={`w-2 h-2 rounded-full ${langFlash ? 'bg-indigo-300 animate-ping' : 'bg-indigo-400 animate-ping'}`} />
                {language || 'Detecting speech...'}
              </div>
            </div>
          </div>

          {/* First Audio Stopwatch Badge */}
          <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3 flex items-center space-x-3 shadow-inner">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
              <Timer className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400 font-mono font-medium">First Audio</div>
              <div className="text-xs font-semibold font-mono flex items-center gap-1">
                <span className={firstAudioLatency && firstAudioLatency < 800 ? 'text-emerald-400' : 'text-amber-400'}>
                  {firstAudioLatency ? `${firstAudioLatency} ms` : '< 800 ms'}
                </span>
                <span className="text-[10px] text-slate-500">(Target &lt;800ms)</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Central Glowing Voice Orb */}
      <div className="py-1.5 flex flex-col items-center justify-center">
        <VoiceOrb onToggleMic={onToggleShift} 
          status={agentStatus} 
          isConnected={isConnected} 
          onInterrupt={onInterrupt}
        />
        
      </div>

      {/* Edge Control Controls (Glove-Friendly Touch Area) */}
      <div className="space-y-3">
        {/* Main Glove-Friendly Shift Call Toggle Button */}
        <button
          onClick={onToggleShift}
          className={`w-full py-4 px-6 rounded-2xl font-bold text-base flex items-center justify-center space-x-3 transition-all duration-300 shadow-xl cursor-pointer active:scale-[0.98] ${
            isShiftActive
              ? 'bg-rose-600 hover:bg-rose-500 text-white shadow-rose-900/40 border-2 border-rose-400'
              : 'bg-cyan-600 hover:bg-cyan-500 text-white shadow-cyan-900/40 border-2 border-cyan-400'
          }`}
        >
          {isShiftActive ? (
            <>
              <MicOff className="w-6 h-6 animate-pulse" />
              <span>END SHIFT CALL (MUTE EDGE)</span>
            </>
          ) : (
            <>
              <Mic className="w-6 h-6 animate-bounce" />
              <span>START SHIFT CALL (HANDS-FREE)</span>
            </>
          )}
        </button>

        {/* Bluetooth / Audio Output Selector */}
        <AudioOutputSelector />

        {/* 82 dB Cold-Room Acoustic Simulation Toggle */}
        <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-3 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
              isNoiseSimulated ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40' : 'bg-slate-800 text-slate-500'
            }`}>
              <Radio className={`w-4 h-4 ${isNoiseSimulated ? 'animate-spin' : ''}`} />
            </div>
            <div>
              <div className="text-xs font-semibold text-slate-200">82 dB Cold-Room Noise + DSP</div>
              <div className="text-[10px] text-slate-400">Active Noise Gate + Fan Rumble Sim</div>
            </div>
          </div>

          <button
            onClick={toggleNoiseSimulation}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
              isNoiseSimulated 
                ? 'bg-amber-500 text-slate-950 hover:bg-amber-400 shadow-md shadow-amber-500/30' 
                : 'bg-slate-800 text-slate-400 hover:text-white border border-slate-700'
            }`}
          >
            {isNoiseSimulated ? 'COLD ROOM ON' : 'ENABLE 82 dB'}
          </button>
        </div>

        {/* Quick Voice Demo Triggers for Glove/Cold-Room Convenience */}
        <div className="space-y-1.5 pt-1">
          <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
            <span className="flex items-center gap-1">
              <Sparkles className="w-3 h-3 text-cyan-400" />
              Hands-Free Shift Test Utterances:
            </span>
            <span className="text-[10px] text-slate-500">Tap to speak</span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            {sampleVoicePrompts.map((p, idx) => (
              <button
                key={idx}
                onClick={() => onSendText(p.query)}
                className="text-left p-2.5 rounded-xl bg-slate-800/70 hover:bg-slate-700/80 border border-slate-700/80 hover:border-cyan-500/50 transition-all cursor-pointer active:scale-95 group"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200 group-hover:text-cyan-300 truncate">{p.title}</span>
                </div>
                <div className="text-[10px] text-slate-400 truncate mt-0.5">{p.subtitle}</div>
                <div className="mt-1 inline-block text-[9px] px-1.5 py-0.5 rounded bg-slate-900 text-cyan-400/80 font-mono">
                  {p.langTag}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
