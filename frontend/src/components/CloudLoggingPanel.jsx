import { useState, useEffect, useRef } from 'react';
import { ScrollText, RefreshCw, CheckCircle2, Circle } from 'lucide-react';

const SEV_STYLES = {
  ERROR:   { bar: 'bg-red-500',    text: 'text-red-400',    badge: 'bg-red-950 text-red-400 border-red-800' },
  WARNING: { bar: 'bg-amber-500',  text: 'text-amber-400',  badge: 'bg-amber-950 text-amber-400 border-amber-800' },
  NOTICE:  { bar: 'bg-blue-500',   text: 'text-blue-400',   badge: 'bg-blue-950 text-blue-400 border-blue-800' },
  INFO:    { bar: 'bg-emerald-500',text: 'text-emerald-400',badge: 'bg-emerald-950 text-emerald-400 border-emerald-800' },
  DEFAULT: { bar: 'bg-slate-500',  text: 'text-slate-400',  badge: 'bg-slate-800 text-slate-400 border-slate-700' },
};

const EVENT_COLOR = {
  SESSION_START:   'text-cyan-400',
  SESSION_END:     'text-slate-400',
  SESSION_ERROR:   'text-red-400',
  VOICE_QUERY:     'text-violet-400',
  TEXT_QUERY:      'text-indigo-400',
  SAFETY_BLOCK:    'text-rose-400',
  GXP_ACTION:      'text-amber-400',
  SERVER_STARTUP:  'text-emerald-400',
};

function getSev(sev) {
  return SEV_STYLES[sev] || SEV_STYLES.DEFAULT;
}

export default function CloudLoggingPanel() {
  const [entries, setEntries]   = useState([]);
  const [active, setActive]     = useState(false);
  const [logName, setLogName]   = useState('');
  const [loading, setLoading]   = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const intervalRef = useRef(null);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const r = await fetch('/api/logs/recent?limit=30');
      const d = await r.json();
      setEntries(d.entries || []);
      setActive(d.cloud_logging_active || false);
      setLogName(d.log_name || '');
    } catch {
      /* silently ignore */
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const r = await fetch('/api/logs/recent?limit=30');
        const d = await r.json();
        if (!cancelled) {
          setEntries(d.entries || []);
          setActive(d.cloud_logging_active || false);
          setLogName(d.log_name || '');
        }
      } catch { /* ignore */ }
      finally { if (!cancelled) setLoading(false); }
    };
    load();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!autoRefresh) {
      clearInterval(intervalRef.current);
      return;
    }
    intervalRef.current = setInterval(fetchLogs, 5000);
    return () => clearInterval(intervalRef.current);
  }, [autoRefresh]);

  const sevCounts = entries.reduce((acc, e) => {
    acc[e.severity] = (acc[e.severity] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <ScrollText className="w-4 h-4 text-teal-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Cloud Logging
          </h3>
          <div className="flex items-center gap-1">
            {active
              ? <CheckCircle2 className="w-3 h-3 text-emerald-400" />
              : <Circle className="w-3 h-3 text-slate-500" />}
            <span className={`text-[9px] font-mono ${active ? 'text-emerald-400' : 'text-slate-500'}`}>
              {active ? 'Cloud Logging Active' : 'stdout fallback'}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {/* Severity summary badges */}
          {['ERROR','WARNING','NOTICE','INFO'].map(s => sevCounts[s] ? (
            <span key={s} className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${getSev(s).badge}`}>
              {sevCounts[s]} {s}
            </span>
          ) : null)}
          <button
            onClick={() => setAutoRefresh(v => !v)}
            className={`text-[9px] font-mono px-2 py-1 rounded-lg border transition-colors cursor-pointer ${
              autoRefresh
                ? 'bg-teal-900/60 border-teal-700/50 text-teal-300'
                : 'bg-slate-800 border-slate-700 text-slate-400'
            }`}
          >
            {autoRefresh ? '⏸ Auto' : '▶ Auto'}
          </button>
          <button
            onClick={fetchLogs}
            disabled={loading}
            className="p-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 transition-colors cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Log name */}
      {logName && (
        <div className="text-[9px] font-mono text-slate-500 truncate">
          Log: {logName}
        </div>
      )}

      {/* Log entries */}
      <div className="space-y-1 max-h-64 overflow-y-auto pr-1 font-mono">
        {entries.length === 0 ? (
          <div className="text-center text-xs text-slate-500 py-6">
            No log entries yet — start a voice session to generate logs.
          </div>
        ) : (
          entries.map((e, i) => {
            const sev = getSev(e.severity);
            const evColor = EVENT_COLOR[e.event_type] || 'text-slate-300';
            const ts = e.timestamp ? e.timestamp.slice(11, 19) : '';
            return (
              <div key={i} className="flex items-start gap-2 bg-slate-950/60 rounded-lg px-2 py-1.5 border border-slate-800/40">
                <div className={`w-0.5 self-stretch rounded-full flex-shrink-0 ${sev.bar}`} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-[9px] text-slate-500">{ts}</span>
                    <span className={`text-[10px] font-bold ${evColor}`}>{e.event_type}</span>
                    <span className={`text-[9px] px-1 py-0.5 rounded border ${sev.badge}`}>{e.severity}</span>
                    {e.language && (
                      <span className="text-[9px] text-indigo-400">{e.language}</span>
                    )}
                    {e.operator && e.operator !== 'field_operator' && (
                      <span className="text-[9px] text-slate-500">{e.operator}</span>
                    )}
                  </div>
                  {e.details && (
                    <div className="text-[10px] text-slate-400 truncate mt-0.5">{e.details}</div>
                  )}
                  {e.session_id && (
                    <div className="text-[9px] text-slate-600">session: {e.session_id}</div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>Google Cloud Logging · vaanirx-gxp-events</span>
        <span className="text-teal-400">{entries.length} entries · refreshes every 5s</span>
      </div>
    </div>
  );
}
