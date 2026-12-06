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
  const [mode, setMode] = useState('login'); // 'login' | 'set-pin'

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

        {mode === 'login'
          ? <LoginForm onLogin={onLogin} onSetPin={() => setMode('set-pin')} />
          : <SetPinForm onDone={() => setMode('login')} />}

        <p className="mt-4 text-center text-xs text-slate-600">
          21 CFR Part 11 · ALCOA+ · Append-only audit trail
        </p>
      </div>
    </div>
  );
}

function LoginForm({ onLogin, onSetPin }) {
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

      <button type="button" onClick={onSetPin}
        className="mt-3 w-full rounded-lg border border-slate-700 py-2 text-xs text-slate-400 transition hover:border-slate-500 hover:text-slate-200">
        Set / Reset PIN
      </button>
    </form>
  );
}

function SetPinForm({ onDone }) {
  const [userId, setUserId] = useState('');
  const [newPin, setNewPin] = useState('');
  const [confirm, setConfirm] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!userId.trim() || !newPin.trim()) { setError('User ID and new PIN are required.'); return; }
    if (newPin.length < 4) { setError('PIN must be at least 4 characters.'); return; }
    if (newPin !== confirm) { setError('PINs do not match.'); return; }
    setError(''); setLoading(true);
    try {
      const res = await fetch('/api/auth/set-pin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId.trim(), new_pin: newPin }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.detail || 'Failed to set PIN.'); setLoading(false); return; }
      setMsg(`PIN set for ${data.full_name}. You can now sign in.`);
      setLoading(false);
    } catch {
      setError('Cannot reach server.');
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="rounded-xl border border-slate-700 bg-slate-900 p-8 shadow-2xl">
      <h2 className="mb-1 text-lg font-semibold text-slate-200">Set PIN</h2>
      <p className="mb-6 text-xs text-slate-500">Enter your User ID and choose a new PIN.</p>

      <label className="mb-1 block text-xs font-medium text-slate-400">User ID</label>
      <input
        type="text" value={userId} onChange={(e) => setUserId(e.target.value)}
        placeholder="e.g. OP-1001"
        className="mb-4 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />

      <label className="mb-1 block text-xs font-medium text-slate-400">New PIN</label>
      <input
        type="password" value={newPin} onChange={(e) => setNewPin(e.target.value)}
        placeholder="Min 4 characters" inputMode="numeric"
        className="mb-4 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />

      <label className="mb-1 block text-xs font-medium text-slate-400">Confirm PIN</label>
      <input
        type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)}
        placeholder="Repeat PIN" inputMode="numeric"
        className="mb-6 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
      />

      {error && <p className="mb-4 rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{error}</p>}
      {msg   && <p className="mb-4 rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}

      <button type="submit" disabled={loading}
        className="w-full rounded-lg bg-violet-600 py-2 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50">
        {loading ? 'Saving…' : 'Set PIN'}
      </button>

      <button type="button" onClick={onDone}
        className="mt-3 w-full rounded-lg border border-slate-700 py-2 text-xs text-slate-400 transition hover:border-slate-500 hover:text-slate-200">
        Back to Sign in
      </button>
    </form>
  );
}

export function UserBadge({ user, onLogout }) {
  if (!user) return null;
  const roleLabel = ROLE_LABELS[user.role] ?? user.role;
  const roleColor = ROLE_COLORS[user.role] ?? 'text-slate-400';
  return (
    <div className="flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/60 px-2 py-1">
      <span className="text-xs text-slate-300">{user.full_name}</span>
      <span className={`text-xs font-semibold ${roleColor}`}>{roleLabel}</span>
      <button onClick={onLogout} className="ml-1 text-[10px] text-slate-500 hover:text-slate-300" title="Sign out">✕</button>
    </div>
  );
}
