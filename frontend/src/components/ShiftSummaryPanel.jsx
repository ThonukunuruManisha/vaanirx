import { useState, useEffect } from 'react';
import { FileText, Zap, Languages, Activity, RefreshCw, Play } from 'lucide-react';

export default function ShiftSummaryPanel({ summary: wsSummary, currentUser }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  // Load the latest persisted summary when tab opens
  useEffect(() => {
    fetchLatest();
  }, []);

  // If the WebSocket delivers a fresh summary, use it
  useEffect(() => {
    if (wsSummary) setSummary(wsSummary);
  }, [wsSummary]);

  const fetchLatest = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/shift-summary/latest');
      if (res.ok) {
        const data = await res.json();
        if (data && data.summary) setSummary(data);
      }
    } catch {
      setError('Could not load summary.');
    } finally {
      setLoading(false);
    }
  };

  const generateNow = async () => {
    setGenerating(true);
    setError('');
    try {
      const role = currentUser?.role || 'field_operator';
      const isQAorAdmin = ['qa_lead', 'admin'].includes(role);

      const logsRes = await fetch('/api/logs/recent?limit=50');
      const logsRaw = logsRes.ok ? await logsRes.json() : [];
      const logsData = Array.isArray(logsRaw) ? logsRaw : (Array.isArray(logsRaw?.logs) ? logsRaw.logs : []);
      const transcript = logsData.map(l =>
        `[${l.ts_utc || l.timestamp || ''}] ${l.operator_id || ''}: ${l.event || l.message || JSON.stringify(l)}`
      );

      const uid = encodeURIComponent(currentUser?.user_id || '');
      const mvtRes = await fetch(`/api/v2/movement-requests?actor_role=${encodeURIComponent(role)}&actor_id=${uid}`);
      const mvtRaw = mvtRes.ok ? await mvtRes.json() : [];
      const mvtData = Array.isArray(mvtRaw) ? mvtRaw : [];
      const actions = mvtData.slice(0, 20).map(m =>
        `${m.movement_type} ${m.qty} units of ${m.batch_id}${m.destination_location_id ? ` -> ${m.destination_location_id}` : ''} — ${m.reason || ''} (${m.status})`
      );

      const res = await fetch('/api/shift-summary', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript, actions, language: 'English' }),
      });
      if (res.ok) {
        const data = await res.json();
        setSummary(data);
      } else {
        setError('Generation failed. Try again.');
      }
    } catch {
      setError('Could not generate summary.');
    } finally {
      setGenerating(false);
    }
  };

  const timeAgo = (ts) => {
    if (!ts) return '';
    const diff = Math.floor((Date.now() - new Date(ts).getTime()) / 1000);
    if (diff < 60) return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return new Date(ts).toLocaleDateString();
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <FileText className="w-4 h-4 text-amber-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Shift Summary
          </h3>
          {summary?.ts_utc && (
            <span className="text-[9px] text-slate-500 font-mono">· {timeAgo(summary.ts_utc)}</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1">
            <Zap className="w-3 h-3 text-amber-400" />
            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-800">
              Flash · background
            </span>
          </div>
          <button
            onClick={fetchLatest}
            disabled={loading}
            title="Reload last saved summary"
            className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400 disabled:opacity-50"
          >
            <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {error && (
        <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{error}</p>
      )}

      {/* Content */}
      {!summary ? (
        <div className="text-center py-8 space-y-2">
          <div className="text-xs text-slate-500 font-mono">No summary yet</div>
          <div className="text-[10px] text-slate-600 max-w-xs mx-auto">
            Automatically generated when a voice session ends, or generate one now from recent activity.
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {/* Meta badges */}
          <div className="flex flex-wrap gap-2">
            {summary.language && (
              <span className="flex items-center gap-1 text-[9px] font-mono px-2 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800">
                <Languages className="w-2.5 h-2.5" />
                {summary.language}
              </span>
            )}
            {summary.turns != null && (
              <span className="flex items-center gap-1 text-[9px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                <Activity className="w-2.5 h-2.5" />
                {summary.turns} turns
              </span>
            )}
            {summary.actions != null && (
              <span className="flex items-center gap-1 text-[9px] font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                {summary.actions} GxP actions
              </span>
            )}
          </div>

          {/* Summary text */}
          <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-3">
            <p className="text-[11px] text-slate-200 leading-relaxed whitespace-pre-wrap">
              {summary.summary}
            </p>
          </div>

          {/* Model attribution */}
          <div className="text-[9px] font-mono text-slate-600 text-right">
            {summary.model || 'gemini-2.5-flash'} · {summary.ts_utc ? new Date(summary.ts_utc).toLocaleString() : 'auto-generated'}
          </div>
        </div>
      )}

      {/* Generate button */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60">
        <span className="text-[10px] font-mono text-slate-500">Gemini Flash · ~₹0.05/summary</span>
        <button
          onClick={generateNow}
          disabled={generating}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-700 hover:bg-amber-600 disabled:opacity-50 text-white text-[11px] font-semibold"
        >
          {generating ? (
            <RefreshCw className="w-3 h-3 animate-spin" />
          ) : (
            <Play className="w-3 h-3" />
          )}
          {generating ? 'Generating…' : 'Generate Now'}
        </button>
      </div>
    </div>
  );
}
