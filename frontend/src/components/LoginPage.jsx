import { useState } from 'react';

const ROLE_LABELS = {
  field_operator: 'Field Operator',
  medical_rep: 'Medical Rep',
  qa_lead: 'QA Lead',
  safety_officer: 'Safety Officer',
  admin: 'Admin',
};

const ROLE_COLORS = {
  field_operator: 'text-sky-400',
  medical_rep: 'text-emerald-400',
  qa_lead: 'text-violet-400',
  safety_officer: 'text-amber-400',
  admin: 'text-rose-400',
};

export default function LoginPage({ onLogin }) {
  return (
    <div className="flex h-screen w-screen items-center justify-center bg-slate-950 text-slate-100">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="mb-2 text-3xl font-bold tracking-tight">
            <span className="text-sky-400">Vaani</span>
            <span className="text-violet-400">Rx</span>
          </div>
          <p className="text-sm text-slate-400">GxP Field Intelligence Platform</p>
        </div>

        <LoginForm onLogin={onLogin} />

        <p className="mt-4 text-center text-xs text-slate-600">
          21 CFR Part 11 · ALCOA+ · Append-only audit trail
        </p>
        <p className="mt-1 text-center text-xs text-slate-700">
          PIN resets are managed by your System Administrator.
        </p>
      </div>
    </div>
  );
}

function LoginForm({ onLogin }) {
  const [userId, setUserId] = useState('');
  const [pin, setPin] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!userId.trim() || !pin.trim()) { setError('User ID and PIN are required.'); return; }
    setError('');
    setLoading(true);
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId.trim(), pin }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.detail || 'Login failed.'); setLoading(false); return; }
      onLogin(data);
    } catch {
      setError('Cannot reach server. Check backend is running.');
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="rounded-xl border border-slate-700 bg-slate-900 p-8 shadow-2xl">
      <h2 className="mb-6 text-lg font-semibold text-slate-200">Sign in</h2>

      <label className="mb-1 block text-xs font-medium text-slate-400">User ID</label>
      <input
        type="text" value={userId} onChange={(e) => setUserId(e.target.value)}
        placeholder="e.g. OP-1001 or QA-1001"
        autoComplete="username"
        className="mb-4 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />

      <label className="mb-1 block text-xs font-medium text-slate-400">PIN</label>
      <input
        type="password" value={pin} onChange={(e) => setPin(e.target.value)}
        placeholder="Your PIN"
        autoComplete="current-password" inputMode="numeric"
        className="mb-6 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />

      {error && (
        <p className="mb-4 rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{error}</p>
      )}

      <button type="submit" disabled={loading}
        className="w-full rounded-lg bg-sky-600 py-2 text-sm font-semibold text-white transition hover:bg-sky-500 disabled:cursor-not-allowed disabled:opacity-50">
        {loading ? 'Signing in…' : 'Sign in'}
      </button>

    </form>
  );
}

export function UserBadge({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  if (!user) return null;
  const effectiveRole = user.role || (String(user.user_id || '').startsWith('MR-') ? 'medical_rep' : 'field_operator');
  const roleLabel = ROLE_LABELS[effectiveRole] ?? effectiveRole;
  const roleColor = ROLE_COLORS[effectiveRole] ?? 'text-slate-400';
  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen(v => !v)}
        title="User Profile & Session Menu"
        aria-label="User Profile Menu"
        className="flex flex-col justify-center items-center w-8 h-8 rounded-lg border border-slate-700 bg-slate-900/90 hover:border-cyan-500/70 gap-1 transition shadow-md"
      >
        <span className="w-4 h-0.5 bg-slate-200 rounded-full" />
        <span className="w-4 h-0.5 bg-slate-200 rounded-full" />
        <span className="w-4 h-0.5 bg-slate-200 rounded-full" />
      </button>
      {open && (
        <div
          onMouseLeave={() => setOpen(false)}
          className="absolute right-0 mt-2 w-60 rounded-xl border border-slate-700 bg-slate-900/95 backdrop-blur-md p-3.5 shadow-2xl z-50 space-y-2.5 text-left"
        >
          <div className="border-b border-slate-800 pb-2">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">User ID</div>
            <div className="text-xs font-mono font-bold text-cyan-400">{user.user_id}</div>
          </div>
          <div>
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Name</div>
            <div className="text-xs font-semibold text-slate-100">{user.full_name}</div>
          </div>
          <div>
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Role</div>
            <div className={`text-xs font-semibold ${roleColor}`}>{roleLabel}</div>
          </div>
          {user.phone_masked && (
            <div>
              <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Phone</div>
              <div className="text-xs font-mono text-emerald-300">🔒 {user.phone_masked}</div>
            </div>
          )}
          <div className="pt-2 border-t border-slate-800">
            <button
              type="button"
              onClick={onLogout}
              className="w-full py-1.5 rounded-lg bg-rose-950/70 hover:bg-rose-900/80 border border-rose-800/70 text-rose-300 text-xs font-semibold transition"
            >
              Sign Out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
