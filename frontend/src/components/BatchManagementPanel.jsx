import { useState, useEffect, useCallback } from 'react';
import {
  RefreshCw, Plus, Package, Bell, CheckCircle2, XCircle,
  Clock, AlertTriangle, ChevronRight, CalendarClock,
} from 'lucide-react';

// Returns { label, daysLeft, className } for an expiry date string "YYYY-MM-DD"
function expiryInfo(expDateStr) {
  if (!expDateStr) return { label: '—', daysLeft: null, className: 'text-slate-600' };
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const exp   = new Date(expDateStr); exp.setHours(0, 0, 0, 0);
  const days  = Math.round((exp - today) / 86400000);
  if (days < 0)   return { label: 'EXPIRED',         daysLeft: days, className: 'text-rose-400 font-bold' };
  if (days === 0) return { label: 'Expires today',   daysLeft: 0,    className: 'text-rose-400 font-bold' };
  if (days <= 30) return { label: `${days}d left`,   daysLeft: days, className: 'text-rose-400 font-semibold' };
  if (days <= 90) return { label: `${days}d left`,   daysLeft: days, className: 'text-amber-400 font-semibold' };
  return { label: expDateStr, daysLeft: days, className: 'text-slate-400' };
}

const STATUS_COLORS = {
  RELEASED:        'bg-emerald-950 text-emerald-400 border-emerald-800',
  AVAILABLE:       'bg-emerald-950 text-emerald-400 border-emerald-800',
  ON_HOLD:         'bg-rose-950 text-rose-400 border-rose-800',
  HOLD_REQUESTED:  'bg-amber-950 text-amber-400 border-amber-800',
  PARTIAL_HOLD:    'bg-amber-950 text-amber-400 border-amber-800',
  DISPATCHED:      'bg-slate-800 text-slate-400 border-slate-700',
  EXPIRED:         'bg-rose-950 text-rose-400 border-rose-800',
};

const MVT_LABELS = {
  HOLD_REQUEST:    'Hold',
  DISPATCH:        'Dispatch',
  RESERVE:         'Reserve',
  RELEASE_HOLD:    'Release Hold',
  RETURN_DISPATCH: 'Return Dispatch',
};

const MVT_COLORS = {
  HOLD_REQUEST:    'text-rose-400',
  DISPATCH:        'text-sky-400',
  RESERVE:         'text-amber-400',
  RELEASE_HOLD:    'text-emerald-400',
  RETURN_DISPATCH: 'text-violet-400',
};

function Badge({ className, children }) {
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${className}`}>
      {children}
    </span>
  );
}

function InputField({ label, ...props }) {
  return (
    <div>
      {label && <label className="block text-[11px] font-medium text-slate-400 mb-1">{label}</label>}
      <input
        {...props}
        className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-100
                   placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />
    </div>
  );
}

function SelectField({ label, options, ...props }) {
  return (
    <div>
      {label && <label className="block text-[11px] font-medium text-slate-400 mb-1">{label}</label>}
      <select
        {...props}
        className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-100
                   outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500 cursor-pointer"
      >
        {options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// QA Approvals Panel
// ─────────────────────────────────────────────────────────────────────────────

function QAApprovalsPanel({ currentUser, onApproved }) {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(false);
  const [rejectTarget, setRejectTarget] = useState(null);
  const [rejectReason, setRejectReason] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const fetchRequests = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v2/movement-requests?status=PENDING&actor_role=${currentUser.role}`);
      if (res.ok) setRequests(await res.json());
    } catch (ex) {
      setErr(ex?.message || "Network or server error while submitting movement.");
    } finally {
      setLoading(false);
    }
  }, [currentUser.role]);

  useEffect(() => { fetchRequests(); }, [fetchRequests]);

  // Poll every 10 seconds for new requests
  useEffect(() => {
    const timer = setInterval(fetchRequests, 10000);
    return () => clearInterval(timer);
  }, [fetchRequests]);

  const handleApprove = async (req) => {
    setErr(''); setMsg('');
    const res = await fetch(`/api/v2/movement-requests/${req.request_id}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reviewer_id: currentUser.user_id, reviewer_role: currentUser.role }),
    });
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Approval failed.'); return; }
    setMsg(`Approved: ${req.request_id} — ${MVT_LABELS[req.movement_type]} ${req.qty} units.`);
    fetchRequests();
    onApproved?.();
  };

  const handleReject = async () => {
    if (!rejectReason.trim()) { setErr('Rejection reason is required.'); return; }
    setErr(''); setMsg('');
    const res = await fetch(`/api/v2/movement-requests/${rejectTarget.request_id}/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        reviewer_id: currentUser.user_id,
        reviewer_role: currentUser.role,
        rejection_reason: rejectReason,
      }),
    });
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Rejection failed.'); return; }
    setMsg(`Rejected: ${rejectTarget.request_id}.`);
    setRejectTarget(null);
    setRejectReason('');
    fetchRequests();
  };

  if (requests.length === 0 && !loading) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6 text-center">
        <CheckCircle2 className="w-6 h-6 text-emerald-500 mx-auto mb-2" />
        <p className="text-xs text-slate-400">No pending stock movement requests.</p>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-amber-800/40 bg-amber-950/10 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-amber-800/40 bg-amber-950/20">
        <div className="flex items-center gap-2">
          <Bell className="w-4 h-4 text-amber-400 animate-pulse" />
          <span className="text-xs font-mono font-bold text-amber-300">Pending QA Approvals</span>
          <span className="px-1.5 py-0.5 rounded-full bg-amber-500 text-[9px] text-black font-bold">{requests.length}</span>
        </div>
        <button onClick={fetchRequests} className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400">
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      {msg && <p className="mx-4 mt-3 rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}
      {err && <p className="mx-4 mt-3 rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      {rejectTarget && (
        <div className="mx-4 mt-3 rounded-xl border border-rose-700 bg-slate-900/80 p-4 space-y-3">
          <div className="text-xs font-semibold text-rose-300">
            Reject {rejectTarget.request_id} — {rejectTarget.batch_display}
          </div>
          <InputField
            label="Rejection Reason (required)"
            value={rejectReason}
            onChange={e => setRejectReason(e.target.value)}
            placeholder="State reason for rejection…"
          />
          <div className="flex gap-2 justify-end">
            <button onClick={() => { setRejectTarget(null); setRejectReason(''); }}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400">Cancel</button>
            <button onClick={handleReject}
              className="px-4 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold">Confirm Reject</button>
          </div>
        </div>
      )}

      <div className="p-4 space-y-3">
        {requests.map(req => (
          <div key={req.request_id} className="rounded-xl border border-slate-700 bg-slate-900/80 p-3 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Clock className="w-3.5 h-3.5 text-amber-400" />
                <span className="font-mono font-bold text-xs text-slate-200">{req.request_id}</span>
                <span className={`font-mono text-xs font-bold ${MVT_COLORS[req.movement_type] || 'text-slate-400'}`}>
                  {MVT_LABELS[req.movement_type] || req.movement_type}
                </span>
              </div>
              <span className="text-[10px] text-slate-500 font-mono">
                {req.requested_at_utc?.slice(0, 16).replace('T', ' ')} UTC
              </span>
            </div>

            <div className="grid grid-cols-3 gap-2 text-[11px] font-mono bg-slate-950/60 rounded-lg p-2 border border-slate-800">
              <div><span className="text-slate-500">Batch: </span><span className="text-cyan-300 font-semibold">{req.batch_id}</span></div>
              <div><span className="text-slate-500">Qty: </span><span className="text-white font-bold">{req.qty} units</span></div>
              <div><span className="text-slate-500">By: </span><span className="text-slate-200">{req.requested_by}</span></div>
            </div>

            <div className="text-[11px] text-slate-400 italic">"{req.reason}"</div>

            <div className="flex gap-2 justify-end pt-1">
              <button
                onClick={() => { setRejectTarget(req); setErr(''); }}
                className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-900/40 border border-rose-700 text-rose-300 text-xs font-semibold hover:bg-rose-800/40"
              >
                <XCircle className="w-3.5 h-3.5" /> Reject
              </button>
              <button
                onClick={() => handleApprove(req)}
                className="flex items-center gap-1 px-4 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold"
              >
                <CheckCircle2 className="w-3.5 h-3.5" /> Approve
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Stock Movement Request Form
// ─────────────────────────────────────────────────────────────────────────────

function MovementRequestForm({ batchId, batchData, currentUser, onSubmitted }) {
  const [form, setForm] = useState({ movement_type: 'DISPATCH', qty: '', reason: '', destination_location_id: '' });
  const [resultMsg, setResultMsg] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const [locations, setLocations] = useState([]);

  useEffect(() => {
    fetch(`/api/v2/locations?actor_role=${currentUser.role}`)
      .then(r => r.ok ? r.json() : [])
      .then(data => setLocations(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, [currentUser.role]);

  const isSelfApprove = ['admin', 'qa_lead'].includes(currentUser.role);
  const qtyOnHold = batchData?.qty_on_hold ?? 0;
  const qtyDispatched = batchData?.qty_dispatched ?? 0;
  const isReleaseHold = form.movement_type === 'RELEASE_HOLD';
  const isReturnDispatch = form.movement_type === 'RETURN_DISPATCH';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErr(''); setResultMsg('');
    if (!form.qty || Number(form.qty) <= 0) { setErr('Enter a valid quantity.'); return; }
    if (form.reason.length < 10) { setErr('Reason must be at least 10 characters.'); return; }
    if (form.movement_type === 'DISPATCH' && !form.destination_location_id) {
      setErr('Select a destination location for dispatch.'); return;
    }
    if (isReleaseHold && Number(form.qty) > qtyOnHold) {
      setErr(`Cannot release ${form.qty} units — only ${qtyOnHold} units are on hold.`); return;
    }
    if (isReturnDispatch && Number(form.qty) > qtyDispatched) {
      setErr(`Cannot return ${form.qty} units — only ${qtyDispatched} units are dispatched.`); return;
    }
    setLoading(true);
    try {
      const res = await fetch(
        `/api/v2/batches/${batchId}/movement-requests?actor_id=${currentUser.user_id}&actor_role=${currentUser.role}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ...form, qty: Number(form.qty) }),
        }
      );
      const data = await res.json();
      if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
      if (data.status === 'EXECUTED') {
        setResultMsg(`Executed: ${MVT_LABELS[form.movement_type]} — ${form.qty} units.`);
      } else {
        setResultMsg(`Request ${data.request_id} submitted — awaiting QA approval.`);
      }
      setForm({ movement_type: 'DISPATCH', qty: '', reason: '', destination_location_id: '' });
      onSubmitted?.();
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="rounded-xl border border-slate-700 bg-slate-900/80 p-4 space-y-3">
      <div className="text-xs font-semibold text-slate-200 flex items-center gap-3 flex-wrap">
        <span>Stock Movement — <span className="text-cyan-300">{batchId}</span></span>
        <span className="text-slate-500 font-normal">Available: <span className="text-emerald-300">{batchData?.available_qty ?? batchData?.qty_available ?? '…'}</span></span>
        {qtyOnHold > 0 && (
          <span className="text-slate-500 font-normal">On Hold: <span className="text-rose-400">{qtyOnHold}</span></span>
        )}
        {qtyDispatched > 0 && (
          <span className="text-slate-500 font-normal">Dispatched: <span className="text-violet-400">{qtyDispatched}</span></span>
        )}
      </div>

      {resultMsg && <p className="rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{resultMsg}</p>}
      {err && <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      {isReleaseHold && qtyOnHold === 0 && (
        <p className="rounded-lg border border-amber-800 bg-amber-950/30 px-3 py-2 text-xs text-amber-400">
          No units are currently on hold for this batch.
        </p>
      )}
      {isReturnDispatch && qtyDispatched === 0 && (
        <p className="rounded-lg border border-amber-800 bg-amber-950/30 px-3 py-2 text-xs text-amber-400">
          No dispatched units to return for this batch.
        </p>
      )}

      <div className="grid grid-cols-3 gap-3">
        <SelectField label="Type"
          value={form.movement_type}
          options={[
            { value: 'DISPATCH',         label: 'Dispatch' },
            { value: 'HOLD_REQUEST',     label: 'Hold' },
            { value: 'RESERVE',          label: 'Reserve' },
            { value: 'RELEASE_HOLD',     label: 'Release Hold' },
            { value: 'RETURN_DISPATCH',  label: 'Return Dispatch' },
          ]}
          onChange={e => setForm(f => ({ ...f, movement_type: e.target.value, destination_location_id: '' }))}
        />
        <InputField
          label={isReleaseHold ? `Quantity (max ${qtyOnHold} on hold)` : isReturnDispatch ? `Quantity (max ${qtyDispatched} dispatched)` : 'Quantity'}
          type="number" min="1"
          max={isReleaseHold ? qtyOnHold : isReturnDispatch ? qtyDispatched : undefined}
          value={form.qty}
          onChange={e => setForm(f => ({ ...f, qty: e.target.value }))}
          placeholder="units"
        />
        <InputField label="Reason (min 10 chars)"
          value={form.reason} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} placeholder="Reason for movement…" />
      </div>

      {form.movement_type === 'DISPATCH' && (
        <div className="flex flex-col gap-1">
          <label className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Destination Location <span className="text-rose-400">*</span></label>
          <select
            value={form.destination_location_id}
            onChange={e => setForm(f => ({ ...f, destination_location_id: e.target.value }))}
            className="rounded-lg bg-slate-800 border border-slate-700 text-slate-100 text-xs px-3 py-2 focus:outline-none focus:border-cyan-600"
          >
            <option value="">— Select destination —</option>
            {locations
              .filter(loc => loc.location_id !== batchData?.location_id)
              .map(loc => (
                <option key={loc.location_id} value={loc.location_id}>
                  {loc.location_name || loc.location_id} ({loc.location_id})
                </option>
              ))
            }
          </select>
        </div>
      )}

      {isReleaseHold && (
        <p className="text-[10px] text-emerald-400 font-mono flex items-center gap-1">
          <CheckCircle2 className="w-3 h-3" />
          Released units return to available stock immediately.
        </p>
      )}

      {isReturnDispatch && (
        <p className="text-[10px] text-violet-400 font-mono flex items-center gap-1">
          <CheckCircle2 className="w-3 h-3" />
          Dispatched units returned to available stock at this location.
        </p>
      )}

      {!isSelfApprove && !isReleaseHold && !isReturnDispatch && (
        <p className="text-[10px] text-amber-400 font-mono flex items-center gap-1">
          <AlertTriangle className="w-3 h-3" />
          This request will go to QA for approval before stock is updated.
        </p>
      )}

      {!isSelfApprove && (isReleaseHold || isReturnDispatch) && (
        <p className="text-[10px] text-amber-400 font-mono flex items-center gap-1">
          <AlertTriangle className="w-3 h-3" />
          {isReleaseHold ? 'Release Hold' : 'Return Dispatch'} request will go to QA for approval.
        </p>
      )}

      {resultMsg && <p className="rounded-lg border border-emerald-700 bg-emerald-950/60 px-3 py-1.5 text-xs text-emerald-300">{resultMsg}</p>}
      {err && <p className="rounded-lg border border-rose-700 bg-rose-950/60 px-3 py-1.5 text-xs text-rose-300">{err}</p>}
      <div className="flex justify-end">
        <button type="submit"
          disabled={loading || (isReleaseHold && qtyOnHold === 0) || (isReturnDispatch && qtyDispatched === 0)}
          className={`px-4 py-1.5 rounded-lg disabled:opacity-50 text-white text-xs font-semibold ${
            isReleaseHold
              ? 'bg-emerald-700 hover:bg-emerald-600'
              : isReturnDispatch
                ? 'bg-violet-700 hover:bg-violet-600'
                : 'bg-sky-600 hover:bg-sky-500'
          }`}>
          {loading ? 'Submitting…' : isSelfApprove
            ? (isReleaseHold ? 'Release Hold Now' : isReturnDispatch ? 'Return to Stock Now' : 'Execute Now')
            : 'Submit for QA Approval'}
        </button>
      </div>
    </form>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Batch Create Form
// ─────────────────────────────────────────────────────────────────────────────

function BatchCreateForm({ currentUser, onCreated }) {
  const [products, setProducts] = useState([]);
  const [locations, setLocations] = useState([]);
  const [form, setForm] = useState({
    product_id: '', location_id: '', mfg_date: '', exp_date: '', qty_received: '', batch_id: '',
  });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([
      fetch(`/api/v2/products?actor_role=${currentUser.role}`).then(r => r.ok ? r.json() : []),
      fetch(`/api/v2/locations?actor_role=${currentUser.role}`).then(r => r.ok ? r.json() : []),
    ]).then(([p, l]) => { setProducts(p); setLocations(l); });
  }, [currentUser.role]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    if (!form.product_id || !form.location_id || !form.mfg_date || !form.exp_date || !form.qty_received) {
      setErr('All fields except Batch ID are required.');
      return;
    }
    setLoading(true);
    try {
      const payload = { ...form, qty_received: Number(form.qty_received) };
      if (!payload.batch_id) delete payload.batch_id;
      const res = await fetch(
        `/api/v2/batches?actor_id=${currentUser.user_id}&actor_role=${currentUser.role}`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }
      );
      const data = await res.json();
      if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
      setMsg(`Batch ${data.batch_id} created — ${data.qty_received} units.`);
      setForm({ product_id: '', location_id: '', mfg_date: '', exp_date: '', qty_received: '', batch_id: '' });
      onCreated?.();
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="rounded-xl border border-slate-700 bg-slate-900/80 p-4 space-y-3">
      <div className="text-xs font-semibold text-slate-200">New Batch</div>

      {msg && <p className="rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}
      {err && <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      <div className="grid grid-cols-2 gap-3">
        <SelectField label="Product" value={form.product_id}
          options={[{ value: '', label: '— Select Product —' }, ...products.map(p => ({ value: p.product_id, label: p.product_name || p.product_id }))]}
          onChange={e => setForm(f => ({ ...f, product_id: e.target.value }))}
        />
        <SelectField label="Location" value={form.location_id}
          options={[{ value: '', label: '— Select Location —' }, ...locations.map(l => ({ value: l.location_id, label: `${l.location_id} — ${l.location_name}` }))]}
          onChange={e => setForm(f => ({ ...f, location_id: e.target.value }))}
        />
        <InputField label="Mfg Date" type="date" value={form.mfg_date}
          onChange={e => setForm(f => ({ ...f, mfg_date: e.target.value }))} />
        <InputField label="Exp Date" type="date" value={form.exp_date}
          onChange={e => setForm(f => ({ ...f, exp_date: e.target.value }))} />
        <InputField label="Qty Received" type="number" min="1" value={form.qty_received}
          onChange={e => setForm(f => ({ ...f, qty_received: e.target.value }))} placeholder="units" />
        <InputField label="Batch ID (optional — auto if blank)" value={form.batch_id}
          onChange={e => setForm(f => ({ ...f, batch_id: e.target.value }))} placeholder="e.g. B-5001" />
      </div>

      <div className="flex justify-end">
        <button type="submit" disabled={loading}
          className="px-4 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white text-xs font-semibold">
          {loading ? 'Creating…' : 'Create Batch'}
        </button>
      </div>
    </form>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Main BatchManagementPanel
// ─────────────────────────────────────────────────────────────────────────────

export default function BatchManagementPanel({ currentUser }) {
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedBatch, setSelectedBatch] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterExpiry, setFilterExpiry] = useState('');

  const canCreateBatch  = ['admin', 'field_operator'].includes(currentUser?.role);
  const canMoveStock    = ['admin', 'qa_lead', 'field_operator'].includes(currentUser?.role);
  const canApprove      = ['admin', 'qa_lead'].includes(currentUser?.role);

  const fetchBatches = useCallback(async () => {
    setLoading(true);
    try {
      const qs = [
        filterStatus ? `status=${filterStatus}` : '',
        filterExpiry ? `expiry_filter=${filterExpiry}` : '',
      ].filter(Boolean).join('&');
      const res = await fetch(`/api/v2/batches?actor_role=${currentUser.role}${qs ? '&' + qs : ''}`);
      if (res.ok) setBatches(await res.json());
    } finally {
      setLoading(false);
    }
  }, [currentUser.role, filterStatus, filterExpiry]);

  const fetchPendingCount = useCallback(async () => {
    if (!canApprove) return;
    try {
      const res = await fetch(`/api/v2/movement-requests?status=PENDING&actor_role=${currentUser.role}`);
      if (res.ok) {
        const data = await res.json();
        setPendingCount(Array.isArray(data) ? data.length : 0);
      }
    } catch { /* non-critical */ }
  }, [canApprove, currentUser.role]);

  useEffect(() => { fetchBatches(); }, [fetchBatches]);
  useEffect(() => { fetchPendingCount(); }, [fetchPendingCount]);

  // Poll for pending requests every 15 seconds
  useEffect(() => {
    if (!canApprove) return;
    const timer = setInterval(fetchPendingCount, 15000);
    return () => clearInterval(timer);
  }, [fetchPendingCount, canApprove]);

  const selectedBatchData = batches.find(b => b.batch_id === selectedBatch);

  return (
    <div className="space-y-4">

      {/* QA Approvals (visible to QA + Admin) */}
      {canApprove && pendingCount > 0 && (
        <QAApprovalsPanel
          currentUser={currentUser}
          onApproved={() => { fetchBatches(); fetchPendingCount(); }}
        />
      )}

      {/* QA notification badge when no details expanded */}
      {canApprove && pendingCount === 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 px-4 py-2 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          <span className="text-xs text-slate-400 font-mono">No pending stock movement requests.</span>
        </div>
      )}

      {/* Batch List Header */}
      <div className="rounded-2xl border border-slate-800 bg-slate-950/60 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-slate-900/60">
          <div className="flex items-center gap-2">
            <Package className="w-4 h-4 text-cyan-400" />
            <span className="text-sm font-mono font-bold text-slate-200">Batch Inventory</span>
            {pendingCount > 0 && canApprove && (
              <span className="px-1.5 py-0.5 rounded-full bg-amber-500 text-[9px] text-black font-bold flex items-center gap-0.5">
                <Bell className="w-2.5 h-2.5" /> {pendingCount}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <select
              value={filterStatus}
              onChange={e => setFilterStatus(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-800 px-2 py-1 text-[11px] text-slate-300 outline-none font-mono cursor-pointer"
            >
              <option value="">All Status</option>
              <option value="RELEASED">Released</option>
              <option value="ON_HOLD">On Hold</option>
              <option value="PARTIAL_HOLD">Partial Hold</option>
              <option value="DISPATCHED">Dispatched</option>
            </select>
            <select
              value={filterExpiry}
              onChange={e => setFilterExpiry(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-800 px-2 py-1 text-[11px] text-slate-300 outline-none font-mono cursor-pointer"
            >
              <option value="">All Expiry</option>
              <option value="expiring_soon">Expiring ≤ 90 days</option>
              <option value="expired">Expired</option>
            </select>
            <button onClick={fetchBatches} className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
            {canCreateBatch && (
              <button onClick={() => setShowCreate(v => !v)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold">
                <Plus className="w-3.5 h-3.5" /> New Batch
              </button>
            )}
          </div>
        </div>

        {/* Create Batch Form */}
        {showCreate && canCreateBatch && (
          <div className="p-4 border-b border-slate-800">
            <BatchCreateForm
              currentUser={currentUser}
              onCreated={() => { setShowCreate(false); fetchBatches(); }}
            />
          </div>
        )}

        {/* Batch Table */}
        <div className="p-4">
          {loading ? (
            <div className="text-xs text-slate-400 text-center py-8">Loading batches…</div>
          ) : batches.length === 0 ? (
            <div className="text-xs text-slate-500 text-center py-8">No batches found.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="text-[10px] text-slate-500 border-b border-slate-800">
                    <th className="text-left pb-2">BATCH ID</th>
                    <th className="text-left pb-2">PRODUCT</th>
                    <th className="text-left pb-2">LOCATION</th>
                    <th className="text-right pb-2">AVAILABLE QTY</th>
                    <th className="text-right pb-2">ON HOLD</th>
                    <th className="text-right pb-2">DISPATCHED</th>
                    <th className="text-left pb-2">STATUS</th>
                    <th className="text-left pb-2 flex items-center gap-1">
                      <CalendarClock className="w-3 h-3 text-slate-500" />EXPIRY
                    </th>
                    {canMoveStock && <th className="text-right pb-2">ACTION</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {batches.map(b => (
                    <tr key={b.batch_id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2 text-cyan-300 font-bold">{b.batch_id}</td>
                      <td className="py-2 text-slate-200 max-w-[140px] truncate">{b.product_name || b.product_id}</td>
                      <td className="py-2 text-slate-400">{b.location_id}</td>
                      <td className="py-2 text-right text-emerald-300 font-bold">{(b.available_qty ?? b.qty_available ?? b.quantity ?? 0).toLocaleString()}</td>
                      <td className="py-2 text-right text-rose-400">{(b.qty_on_hold ?? 0).toLocaleString()}</td>
                      <td className="py-2 text-right text-slate-400">{(b.qty_dispatched ?? 0).toLocaleString()}</td>
                      <td className="py-2">
                        <Badge className={STATUS_COLORS[b.status] || 'bg-slate-800 text-slate-400 border-slate-700'}>
                          {b.status}
                        </Badge>
                      </td>
                      <td className="py-2">
                        {(() => {
                          const exp = b.expiry_date || b.exp_date || '';
                          const { label, daysLeft, className } = expiryInfo(exp);
                          return (
                            <span className={`font-mono text-[11px] ${className}`}
                              title={exp || 'No expiry date'}>
                              {daysLeft !== null && daysLeft < 0
                                ? <span className="px-1.5 py-0.5 rounded bg-rose-950 border border-rose-800">{label}</span>
                                : daysLeft !== null && daysLeft <= 90
                                  ? <span className="px-1.5 py-0.5 rounded bg-amber-950 border border-amber-800">{label}</span>
                                  : label
                              }
                            </span>
                          );
                        })()}
                      </td>
                      {canMoveStock && (
                        <td className="py-2 text-right">
                          <button
                            onClick={() => setSelectedBatch(selectedBatch === b.batch_id ? null : b.batch_id)}
                            className="flex items-center gap-1 ml-auto px-2 py-1 rounded-lg bg-sky-900/40 border border-sky-700 text-sky-300 text-[10px] font-semibold hover:bg-sky-800/40"
                          >
                            <ChevronRight className={`w-3 h-3 transition-transform ${selectedBatch === b.batch_id ? 'rotate-90' : ''}`} />
                            Move
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Movement Request Form (shown when a batch row is expanded) */}
      {selectedBatch && canMoveStock && selectedBatchData && (
        <MovementRequestForm
          batchId={selectedBatch}
          batchData={selectedBatchData}
          currentUser={currentUser}
          onSubmitted={() => {
            fetchBatches();
            fetchPendingCount();
            setSelectedBatch(null);
          }}
        />
      )}

    </div>
  );
}
