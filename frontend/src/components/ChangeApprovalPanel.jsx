import { useState } from 'react';
import { ShieldAlert, CheckCircle2, XCircle, Clock, ChevronDown, ChevronUp, KeyRound } from 'lucide-react';

export default function ChangeApprovalPanel({ requests = [], onUpdate }) {
  const [expanded, setExpanded] = useState(true);
  const [processing, setProcessing] = useState(null);

  const pending = requests.filter(r => r.status === 'PENDING_QA_APPROVAL');
  const resolved = requests.filter(r => r.status !== 'PENDING_QA_APPROVAL');

  const handleAction = async (item, action) => {
    setProcessing(`${item.doc_id}-${action}`);
    try {
      await fetch(`/api/change-requests/${item.doc_id}/${action}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ request_id: item.request_id, reviewer: (() => { try { const u = JSON.parse(sessionStorage.getItem('vaanirx_user') || 'null'); return u ? `${u.full_name} (${u.role})` : 'QA Lead'; } catch { return 'QA Lead'; } })() })
      });
      if (onUpdate) onUpdate();
    } catch (err) {
      console.warn('[ChangeApproval] action failed:', err);
    } finally {
      setProcessing(null);
    }
  };

  if (requests.length === 0) {
    return (
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md">
        <div className="flex items-center space-x-2 pb-2 border-b border-slate-800 mb-3">
          <ShieldAlert className="w-4 h-4 text-violet-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Change Approval Queue
          </h3>
        </div>
        <div className="text-xs text-slate-500 text-center py-3 font-mono">
          No pending change requests. All change requests require PIN 4829 or QA approval.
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
          <ShieldAlert className="w-4 h-4 text-violet-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Change Approval Queue
          </h3>
          {pending.length > 0 && (
            <span className="px-1.5 py-0.5 rounded-full bg-violet-500/20 text-violet-300 text-[9px] font-mono font-bold border border-violet-500/30 animate-pulse">
              {pending.length} PENDING
            </span>
          )}
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
      </button>

      {expanded && (
        <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
          {requests.map((item, i) => {
            const isPending = item.status === 'PENDING_QA_APPROVAL';
            const isApproved = item.status === 'APPROVED_BY_QA' || item.status === 'APPROVED_BY_PIN';
            return (
              <div
                key={i}
                className={`p-3 rounded-xl border text-xs space-y-2 ${
                  isPending
                    ? 'bg-violet-950/20 border-violet-700/40'
                    : isApproved
                    ? 'bg-emerald-950/20 border-emerald-800/40'
                    : 'bg-rose-950/20 border-rose-800/40'
                }`}
              >
                {/* Header row */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-1.5">
                    {isPending
                      ? <Clock className="w-3.5 h-3.5 text-violet-400 animate-pulse" />
                      : isApproved
                      ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      : <XCircle className="w-3.5 h-3.5 text-rose-400" />
                    }
                    <span className="font-mono font-bold text-[11px] text-slate-200">{item.request_id}</span>
                    <span className={`text-[9px] px-1.5 py-0.5 rounded font-mono font-bold border ${
                      isPending
                        ? 'bg-violet-950 text-violet-300 border-violet-700'
                        : isApproved
                        ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                        : 'bg-rose-950 text-rose-400 border-rose-800'
                    }`}>
                      {item.status === 'APPROVED_BY_PIN' ? 'PIN APPROVED' :
                       item.status === 'APPROVED_BY_QA' ? 'QA APPROVED' :
                       item.status === 'REJECTED' ? 'REJECTED' : 'PENDING QA'}
                    </span>
                  </div>
                  <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                    {item.change_type}
                  </span>
                </div>

                {/* Description */}
                <p className="text-slate-300 leading-relaxed text-[11px] font-sans">
                  "{item.description}"
                </p>

                {/* Target + meta */}
                <div className="flex items-center justify-between pt-0.5">
                  <div className="flex items-center space-x-2 text-[10px] text-slate-500 font-mono">
                    {item.status === 'APPROVED_BY_PIN' && (
                      <span className="flex items-center gap-1">
                        <KeyRound className="w-3 h-3 text-emerald-400" />
                        PIN 4829 verified
                      </span>
                    )}
                    {item.approved_by && item.status !== 'APPROVED_BY_PIN' && (
                      <span>{item.approved_by?.split(' ')[0]}</span>
                    )}
                    <span>{item.detected_language}</span>
                    <span>·</span>
                    <span>{item.created_at ? item.created_at.slice(0, 10) : 'Today'}</span>
                  </div>

                  {/* Approve / Reject buttons — only for PENDING */}
                  {isPending && (
                    <div className="flex items-center space-x-1.5">
                      <button
                        onClick={() => handleAction(item, 'reject')}
                        disabled={!!processing}
                        className="px-2 py-1 rounded-lg bg-rose-700/70 hover:bg-rose-600 text-white text-[10px] font-bold font-mono transition-colors border border-rose-500 cursor-pointer active:scale-95 disabled:opacity-50"
                      >
                        {processing === `${item.doc_id}-reject` ? '...' : 'Reject'}
                      </button>
                      <button
                        onClick={() => handleAction(item, 'approve')}
                        disabled={!!processing}
                        className="px-2 py-1 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 text-white text-[10px] font-bold font-mono transition-colors border border-emerald-500 cursor-pointer active:scale-95 disabled:opacity-50"
                      >
                        {processing === `${item.doc_id}-approve` ? 'Approving...' : 'Approve (QA)'}
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {!expanded && (
        <div className="text-[10px] text-slate-500 font-mono text-center">
          {pending.length} pending · {resolved.length} resolved
        </div>
      )}
    </div>
  );
}
