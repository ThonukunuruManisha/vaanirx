import { useState } from 'react';
import { BookOpen, CheckCircle2, Clock, Lightbulb, ChevronDown, ChevronUp } from 'lucide-react';

/**
 * Gap 3: Knowledge Capture — "Teach VaaniRx"
 *
 * Displays SOP addenda that were captured from operator voice corrections.
 * QA Lead can approve them here; approved ones get written back to Firestore.
 */
export default function KnowledgeCapture({ addenda = [], onUpdate }) {
  const [expanded, setExpanded] = useState(true);
  const [approving, setApproving] = useState(null);

  const pending = addenda.filter(a => a.status === 'PENDING_QA_REVIEW');
  const approved = addenda.filter(a => a.status === 'APPROVED');

  const handleApprove = async (item) => {
    setApproving(item.doc_id);
    try {
      const res = await fetch(`/api/sop-addenda/${item.doc_id}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ addendum_id: item.addendum_id, reviewer: (() => { try { const u = JSON.parse(sessionStorage.getItem('vaanirx_user') || 'null'); return u ? `${u.full_name} (${u.role})` : 'QA Lead'; } catch { return 'QA Lead'; } })() })
      });
      if (res.ok && onUpdate) onUpdate();
    } catch (err) {
      console.warn('[KnowledgeCapture] Approve failed:', err);
    } finally {
      setApproving(null);
    }
  };

  if (addenda.length === 0) {
    return (
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md">
        <div className="flex items-center space-x-2 pb-2 border-b border-slate-800 mb-3">
          <Lightbulb className="w-4 h-4 text-amber-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Teach VaaniRx — Knowledge Capture
          </h3>
        </div>
        <div className="text-xs text-slate-500 text-center py-3 font-mono">
          Say "Teach VaaniRx: [your correction]" to capture a field fix as a pending SOP addendum.
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md">
      <button
        onClick={() => setExpanded(e => !e)}
        className="w-full flex items-center justify-between pb-2 border-b border-slate-800 mb-3 cursor-pointer"
      >
        <div className="flex items-center space-x-2">
          <Lightbulb className="w-4 h-4 text-amber-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Teach VaaniRx — Knowledge Capture
          </h3>
          {pending.length > 0 && (
            <span className="px-1.5 py-0.5 rounded-full bg-amber-500/20 text-amber-300 text-[9px] font-mono font-bold border border-amber-500/30">
              {pending.length} PENDING
            </span>
          )}
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
      </button>

      {expanded && (
        <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
          {addenda.map((item, i) => (
            <div
              key={i}
              className={`p-3 rounded-xl border text-xs space-y-1.5 ${
                item.status === 'APPROVED'
                  ? 'bg-emerald-950/20 border-emerald-800/40'
                  : 'bg-amber-950/20 border-amber-700/40'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-1.5">
                  {item.status === 'APPROVED'
                    ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    : <Clock className="w-3.5 h-3.5 text-amber-400 animate-pulse" />
                  }
                  <span className="font-mono font-bold text-[11px] text-slate-200">{item.addendum_id}</span>
                  {item.related_sop && item.related_sop !== 'Unspecified' && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-slate-800 text-cyan-400 font-mono">
                      → {item.related_sop}
                    </span>
                  )}
                </div>
                <span className={`text-[9px] font-mono font-bold px-1.5 py-0.5 rounded border ${
                  item.status === 'APPROVED'
                    ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                    : 'bg-amber-950 text-amber-400 border-amber-800'
                }`}>
                  {item.status === 'APPROVED' ? 'APPROVED' : 'PENDING QA'}
                </span>
              </div>

              <p className="text-slate-300 leading-relaxed text-[11px] font-sans">
                "{item.spoken_fix}"
              </p>

              <div className="flex items-center justify-between pt-0.5">
                <div className="flex items-center space-x-1.5">
                  <BookOpen className="w-3 h-3 text-slate-500" />
                  <span className="text-[10px] text-slate-500 font-mono">
                    {item.detected_language} · {item.created_at ? item.created_at.slice(0, 10) : 'Today'}
                  </span>
                </div>
                {item.status === 'PENDING_QA_REVIEW' && (
                  <button
                    onClick={() => handleApprove(item)}
                    disabled={approving === item.doc_id}
                    className="px-2.5 py-1 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 text-white text-[10px] font-bold font-mono transition-colors border border-emerald-500 cursor-pointer active:scale-95 disabled:opacity-50"
                  >
                    {approving === item.doc_id ? 'Approving...' : 'Approve (QA)'}
                  </button>
                )}
                {item.status === 'APPROVED' && (
                  <span className="text-[10px] text-emerald-400 font-mono">
                    ✓ {item.reviewed_by?.split(' ')[0] || 'QA'}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {!expanded && approved.length > 0 && (
        <div className="text-[10px] text-slate-500 font-mono text-center">
          {approved.length} approved · {pending.length} pending review
        </div>
      )}
    </div>
  );
}
