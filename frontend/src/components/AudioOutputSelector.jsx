import { useState, useEffect } from 'react';
import { Bluetooth, Speaker, ChevronDown } from 'lucide-react';

/**
 * Gap 2: Field Resilience — Bluetooth / Audio Output Selector
 *
 * Uses the Web Audio Output API (setSinkId) to route PCM playback to
 * a Bluetooth earpiece or any other enumerated audio output device.
 * Falls back gracefully if the browser doesn't support setSinkId.
 */
export default function AudioOutputSelector({ audioElementRef }) {
  const [devices, setDevices] = useState([]);
  const [selectedId, setSelectedId] = useState('default');
  const [open, setOpen] = useState(false);

  // Static capability check — computed once at render, never changes
  const supported = typeof HTMLAudioElement !== 'undefined' && 'setSinkId' in HTMLAudioElement.prototype;

  useEffect(() => {
    if (!supported || !navigator.mediaDevices) return;
    async function enumerate() {
      try {
        // Must have mic permission first to get labels
        await navigator.mediaDevices.getUserMedia({ audio: true }).catch(() => {});
        const all = await navigator.mediaDevices.enumerateDevices();
        const outputs = all.filter(d => d.kind === 'audiooutput');
        setDevices(outputs);
      } catch {
        // Silently ignore — permission denied or not supported
      }
    }
    enumerate();
    navigator.mediaDevices?.addEventListener('devicechange', enumerate);
    return () => navigator.mediaDevices?.removeEventListener('devicechange', enumerate);
  }, [supported]);

  const handleSelect = async (deviceId) => {
    setSelectedId(deviceId);
    setOpen(false);
    if (!audioElementRef?.current) return;
    try {
      await audioElementRef.current.setSinkId(deviceId);
      console.log(`[AudioOutput] Switched to device: ${deviceId}`);
    } catch (err) {
      console.warn('[AudioOutput] setSinkId failed:', err);
    }
  };

  const selectedLabel = devices.find(d => d.deviceId === selectedId)?.label || 'Default Speaker';
  const hasBluetooth = devices.some(d => d.label?.toLowerCase().includes('bluetooth') || d.label?.toLowerCase().includes('airpod') || d.label?.toLowerCase().includes('earpiece'));

  if (!supported || devices.length === 0) {
    return (
      <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3 flex items-center space-x-3">
        <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center text-slate-500">
          <Speaker className="w-4 h-4" />
        </div>
        <div>
          <div className="text-[10px] uppercase tracking-wider text-slate-400 font-mono font-medium">Audio Output</div>
          <div className="text-xs text-slate-500 font-mono">Default (earpiece auto-routes)</div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative bg-slate-950/70 border border-slate-800 rounded-xl p-3">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center space-x-3 cursor-pointer"
      >
        <div className={`w-8 h-8 rounded-lg flex items-center justify-center border ${
          hasBluetooth
            ? 'bg-blue-500/10 border-blue-500/30 text-blue-400'
            : 'bg-slate-800 border-slate-700 text-slate-400'
        }`}>
          {hasBluetooth ? <Bluetooth className="w-4 h-4" /> : <Speaker className="w-4 h-4" />}
        </div>
        <div className="flex-1 text-left">
          <div className="text-[10px] uppercase tracking-wider text-slate-400 font-mono font-medium">Audio Output</div>
          <div className="text-xs font-semibold text-slate-200 truncate max-w-[140px]">{selectedLabel}</div>
        </div>
        <ChevronDown className={`w-4 h-4 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && (
        <div className="absolute left-0 right-0 top-full mt-1 z-50 bg-slate-900 border border-slate-700 rounded-xl shadow-xl overflow-hidden">
          {devices.map(d => {
            const isBT = d.label?.toLowerCase().includes('bluetooth') || d.label?.toLowerCase().includes('airpod');
            return (
              <button
                key={d.deviceId}
                onClick={() => handleSelect(d.deviceId)}
                className={`w-full flex items-center space-x-2 px-3 py-2 text-xs hover:bg-slate-800 transition-colors cursor-pointer text-left ${
                  d.deviceId === selectedId ? 'bg-slate-800/80 text-cyan-300' : 'text-slate-300'
                }`}
              >
                {isBT ? <Bluetooth className="w-3.5 h-3.5 text-blue-400 flex-shrink-0" /> : <Speaker className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />}
                <span className="truncate">{d.label || `Device ${d.deviceId.slice(0, 8)}`}</span>
                {isBT && <span className="ml-auto text-[9px] px-1.5 py-0.5 rounded bg-blue-900/40 text-blue-300 font-mono flex-shrink-0">BT</span>}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
