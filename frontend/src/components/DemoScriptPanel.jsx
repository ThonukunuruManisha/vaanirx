import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Circle, PlayCircle } from 'lucide-react';

// Each checkpoint: which WS event (or events) confirms it
const CHECKPOINTS = [
  {
    time: '0:00',
    label: 'Cold-room noise + Telugu-English query',
    detail: 'Hyderabad cold-room ~82 dB fan hum, associate asks in Telugu-English',
    events: ['LANGUAGE_DETECTED', 'KNOWLEDGE_RESULTS', 'CITATION_FOUND'],
    tags: ['Telugu', 'Noise'],
  },
  {
    time: '0:30',
    label: 'Mid-answer interruption',
    detail: '"aagu, idi insulin batch" — associate cuts in mid-sentence',
    events: ['CLEAR_AUDIO'],
    tags: ['Interruption'],
  },
  {
    time: '0:55',
    label: 'Cross-lingual SOP answer with citations',
    detail: 'English SOP answered in Telugu; doc IDs shown on screen',
    events: ['CITATION_FOUND'],
    tags: ['Grounded', 'Cross-lingual'],
  },
  {
    time: '1:30',
    label: 'Read-back + PIN → WMS hold + QMS deviation',
    detail: 'PIN 4829 verified → batch hold filed → QMS deviation appears in dashboard',
    events: ['CHANGE_REQUESTED', 'CHANGE_APPROVED', 'ENTERPRISE_DATA'],
    tags: ['Backend action'],
  },
  {
    time: '2:05',
    label: 'Hindi stock check + language switch',
    detail: 'Lucknow supervisor asks for stock in Hindi; agent switches instantly',
    events: ['STOCK_DATA'],
    tags: ['Hindi', 'Stock check'],
  },
  {
    time: '2:35',
    label: 'Tamil AE case auto-drafted',
    detail: 'Madurai MR mentions patient rash → adverse event case filed automatically',
    events: ['AE_LOGGED'],
    tags: ['Tamil', 'Safety'],
  },
];

export default function DemoScriptPanel({ lastWsEvent }) {
  const [checked, setChecked] = useState(() => Array(CHECKPOINTS.length).fill(false));
  const [active, setActive] = useState(null); // index briefly highlighted when event fires
  const timerRef = useRef(null);

  useEffect(() => {
    if (!lastWsEvent) return;
    CHECKPOINTS.forEach((cp, i) => {
      if (!checked[i] && cp.events.includes(lastWsEvent)) {
        setChecked((prev) => {
          const next = [...prev];
          next[i] = true;
          return next;
        });
        setActive(i);
        clearTimeout(timerRef.current);
        timerRef.current = setTimeout(() => setActive(null), 2000);
      }
    });
  }, [lastWsEvent]); // eslint-disable-line react-hooks/exhaustive-deps

  const done = checked.filter(Boolean).length;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <PlayCircle className="w-4 h-4 text-cyan-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            3-Minute Demo Script
          </h3>
        </div>
        <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
          {done}/{CHECKPOINTS.length} checkpoints
        </span>
      </div>

      {/* Checkpoint list */}
      <div className="space-y-2">
        {CHECKPOINTS.map((cp, i) => {
          const isActive = active === i;
          const isDone = checked[i];
          return (
            <div
              key={cp.time}
              className={`flex items-start gap-2.5 rounded-xl px-2.5 py-2 transition-all duration-300 ${
                isActive
                  ? 'bg-cyan-950/40 border border-cyan-700/50'
                  : isDone
                  ? 'bg-slate-950/40 border border-slate-800/40'
                  : 'border border-transparent'
              }`}
            >
              <div className="mt-0.5 flex-shrink-0">
                {isDone ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                ) : (
                  <Circle className="w-3.5 h-3.5 text-slate-600" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-[9px] font-mono text-cyan-500 w-7 flex-shrink-0">{cp.time}</span>
                  <span className={`text-[11px] font-semibold leading-tight ${isDone ? 'text-slate-300' : 'text-slate-400'}`}>
                    {cp.label}
                  </span>
                </div>
                <p className="text-[9px] text-slate-500 mt-0.5 ml-9 leading-relaxed">{cp.detail}</p>
                <div className="flex gap-1 mt-1 ml-9 flex-wrap">
                  {cp.tags.map((t) => (
                    <span key={t} className="text-[8px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Footer */}
      {done === CHECKPOINTS.length && (
        <div className="text-center text-[10px] font-mono text-emerald-400 bg-emerald-950/30 border border-emerald-800/40 rounded-xl py-2">
          All checkpoints hit — demo complete
        </div>
      )}
    </div>
  );
}
