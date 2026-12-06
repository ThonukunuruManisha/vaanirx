import { useState, useEffect, useCallback } from 'react';
import {
  Plus, RefreshCw, Users, MapPin, Package, Building2,
  KeyRound, UserCheck, UserX, Pencil,
} from 'lucide-react';

const ROLE_OPTIONS = [
  { value: 'admin',          label: 'System Admin' },
  { value: 'qa_lead',        label: 'QA Shift Supervisor' },
  { value: 'field_operator', label: 'Cold Room Associate' },
  { value: 'medical_rep',    label: 'Field Medical Rep' },
  { value: 'safety_officer', label: 'Safety Officer' },
];

const ROLE_COLORS = {
  admin:          'text-rose-400 border-rose-700',
  qa_lead:        'text-violet-400 border-violet-700',
  field_operator: 'text-sky-400 border-sky-700',
  medical_rep:    'text-emerald-400 border-emerald-700',
  safety_officer: 'text-amber-400 border-amber-700',
};

function StatusBadge({ ok, label }) {
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
      ok ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
         : 'bg-rose-950 text-rose-400 border-rose-800'
    }`}>{label}</span>
  );
}


function InputField({ label, ...props }) {
  return (
    <div>
      <label className="block text-[11px] font-medium text-slate-400 mb-1">{label}</label>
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
      <label className="block text-[11px] font-medium text-slate-400 mb-1">{label}</label>
      <select
        {...props}
        className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-100
                   outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500 cursor-pointer"
      >
        {options.map(o => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Users Tab
// ─────────────────────────────────────────────────────────────────────────────

function UsersTab({ currentUser }) {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [resetTarget, setResetTarget] = useState(null);
  const [newPin, setNewPin] = useState('');
  const [editTarget, setEditTarget] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const [form, setForm] = useState({
    full_name: '', role: 'field_operator', phone: '', pin: '', preferred_language: 'English',
  });

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v2/users?actor_role=${currentUser.role}`);
      if (res.ok) setUsers(await res.json());
    } finally {
      setLoading(false);
    }
  }, [currentUser.role]);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    if (!form.full_name.trim() || !form.pin.trim()) { setErr('Name and PIN are required.'); return; }
    if (!/^\d{4}$/.test(form.pin)) { setErr('PIN must be exactly 4 digits.'); return; }
    if (form.phone && !/^\d{10}$/.test(form.phone)) { setErr('Phone number must be exactly 10 digits.'); return; }
    const res = await fetch(
      `/api/v2/users?actor_id=${currentUser.user_id}&actor_role=${currentUser.role}`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(form) }
    );
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
    setMsg(`User ${data.user_id} (${data.full_name}) created.`);
    setForm({ full_name: '', role: 'field_operator', phone: '', pin: '', preferred_language: 'English' });
    setShowForm(false);
    fetchUsers();
  };

  const handleResetPin = async () => {
    setErr(''); setMsg('');
    if (!newPin || newPin.length !== 4) { setErr('PIN must be exactly 4 digits.'); return; }
    if (!/^\d{4}$/.test(newPin)) { setErr('PIN must contain numbers only.'); return; }
    const res = await fetch(`/api/v2/users/${resetTarget.user_id}/reset-pin`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ new_pin: newPin, actor_id: currentUser.user_id, actor_role: currentUser.role }),
    });
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
    setMsg(`PIN reset for ${data.full_name}.`);
    setResetTarget(null);
    setNewPin('');
  };

  const handleToggleStatus = async (user) => {
    const res = await fetch(`/api/v2/users/${user.user_id}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        actor_id: currentUser.user_id,
        actor_role: currentUser.role,
        is_active: !user.is_active,
      }),
    });
    if (res.ok) { fetchUsers(); }
  };

  const handleEditUser = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    if (!editForm.full_name?.trim()) { setErr('Full name is required.'); return; }
    if (editForm.phone && !/^\d{10}$/.test(editForm.phone)) { setErr('Phone number must be exactly 10 digits.'); return; }
    const res = await fetch(`/api/v2/users/${editTarget.user_id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        actor_id: currentUser.user_id,
        actor_role: currentUser.role,
        full_name: editForm.full_name,
        role: editForm.role,
        phone: editForm.phone || '',
        preferred_language: editForm.preferred_language,
        assigned_location_ids: [],
      }),
    });
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Failed to update user.'); return; }
    setMsg(`User ${data.user_id} (${data.full_name}) updated.`);
    setEditTarget(null);
    setEditForm({});
    fetchUsers();
  };

  return (
    <div className="space-y-4">
      {/* Messages */}
      {msg && <p className="rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}
      {err && <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      {/* Header */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-400 font-mono">{users.length} users</span>
        <div className="flex gap-2">
          <button onClick={fetchUsers} className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setShowForm(v => !v)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" /> Add User
          </button>
        </div>
      </div>

      {/* Add User Form */}
      {showForm && (
        <form onSubmit={handleCreate} className="rounded-xl border border-slate-700 bg-slate-900/80 p-4 space-y-3">
          <div className="text-xs font-semibold text-slate-200 mb-1">New User</div>
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Full Name" value={form.full_name}
              onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} placeholder="e.g. Ramesh Kumar" />
            <SelectField label="Role" value={form.role} options={ROLE_OPTIONS}
              onChange={e => setForm(f => ({ ...f, role: e.target.value }))} />
            <InputField label="Phone Number (Unique & Encrypted)" type="tel" value={form.phone}
              onChange={e => setForm(f => ({ ...f, phone: e.target.value.replace(/\D/g, '').slice(0, 10) }))}
              placeholder="10-digit mobile number" maxLength={10} inputMode="numeric" />
            <InputField label="Initial PIN (4 digits)" type="password" inputMode="numeric"
              value={form.pin} onChange={e => setForm(f => ({ ...f, pin: e.target.value.replace(/\D/g, '').slice(0, 4) }))}
              placeholder="••••" maxLength={4} />
            <InputField label="Preferred Language" value={form.preferred_language}
              onChange={e => setForm(f => ({ ...f, preferred_language: e.target.value }))} placeholder="English" />
          </div>
          {err && <p className="text-[11px] text-rose-400 font-mono">✕ {err}</p>}
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => { setShowForm(false); setErr(''); setMsg(''); }}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400 hover:text-slate-200">
              Cancel
            </button>
            <button type="submit"
              className="px-4 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold">
              Register User
            </button>
          </div>
        </form>
      )}

      {/* Edit User modal */}
      {editTarget && (
        <form onSubmit={handleEditUser} className="rounded-xl border border-sky-700 bg-slate-900/80 p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Pencil className="w-3.5 h-3.5 text-sky-400" />
            <span className="text-xs font-semibold text-sky-300">Edit User — {editTarget.user_id}</span>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <InputField
              label="Full Name"
              value={editForm.full_name ?? ''}
              onChange={e => setEditForm(f => ({ ...f, full_name: e.target.value }))}
              placeholder="Full name"
            />
            <SelectField
              label="Role"
              value={editForm.role ?? ''}
              options={ROLE_OPTIONS}
              onChange={e => setEditForm(f => ({ ...f, role: e.target.value }))}
            />
            <InputField
              label="Update Phone Number (Unique & Encrypted)"
              type="tel"
              value={editForm.phone ?? ''}
              onChange={e => setEditForm(f => ({ ...f, phone: e.target.value.replace(/\D/g, '').slice(0, 10) }))}
              placeholder="10-digit mobile number"
              maxLength={10}
              inputMode="numeric"
            />
            <InputField
              label="Preferred Language"
              value={editForm.preferred_language ?? ''}
              onChange={e => setEditForm(f => ({ ...f, preferred_language: e.target.value }))}
              placeholder="English"
            />
          </div>
          {err && <p className="text-[11px] text-rose-400 font-mono">✕ {err}</p>}
          <div className="flex gap-2 justify-end pt-1">
            <button
              type="button"
              onClick={() => { setEditTarget(null); setEditForm({}); setErr(''); }}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400 hover:text-slate-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold"
            >
              Save Changes
            </button>
          </div>
        </form>
      )}

      {/* Reset PIN modal */}
      {resetTarget && (
        <div className="rounded-xl border border-violet-700 bg-slate-900/80 p-4 space-y-3">
          {/* Header */}
          <div className="flex items-center gap-2">
            <KeyRound className="w-3.5 h-3.5 text-violet-400" />
            <span className="text-xs font-semibold text-violet-300">
              Reset PIN — {resetTarget.full_name}
            </span>
            <span className="text-[10px] font-mono text-slate-500">({resetTarget.user_id})</span>
          </div>

          {/* 4-box PIN entry */}
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-2">
              New 4-Digit PIN
            </label>
            <div className="flex items-center gap-2">
              {[0, 1, 2, 3].map(i => (
                <input
                  key={i}
                  id={`pin-box-${i}`}
                  type="password"
                  inputMode="numeric"
                  maxLength={1}
                  value={newPin[i] || ''}
                  onChange={e => {
                    const digit = e.target.value.replace(/\D/g, '').slice(-1);
                    const arr = newPin.split('');
                    arr[i] = digit;
                    const next = arr.join('').slice(0, 4);
                    setNewPin(next);
                    setErr('');
                    if (digit && i < 3) {
                      document.getElementById(`pin-box-${i + 1}`)?.focus();
                    }
                  }}
                  onKeyDown={e => {
                    if (e.key === 'Backspace' && !newPin[i] && i > 0) {
                      document.getElementById(`pin-box-${i - 1}`)?.focus();
                    }
                  }}
                  className={`w-11 h-11 text-center text-lg font-bold rounded-lg border bg-slate-800 text-slate-100 outline-none transition-colors
                    ${newPin[i]
                      ? 'border-violet-500 ring-1 ring-violet-500'
                      : 'border-slate-600 focus:border-violet-400'
                    }`}
                />
              ))}

              {/* Live indicator dots */}
              <div className="flex items-center gap-1 ml-2">
                {[0, 1, 2, 3].map(i => (
                  <div
                    key={i}
                    className={`w-2 h-2 rounded-full transition-colors ${
                      newPin.length > i ? 'bg-violet-400' : 'bg-slate-700'
                    }`}
                  />
                ))}
              </div>

              {/* Character count / validation feedback */}
              <span className={`text-[11px] font-mono ml-1 ${
                newPin.length === 4 ? 'text-emerald-400' : 'text-slate-500'
              }`}>
                {newPin.length}/4
              </span>
            </div>

            {/* Inline error — shown only when > 4 attempted or non-numeric */}
            {err && (
              <p className="mt-2 text-[11px] text-rose-400 font-mono flex items-center gap-1">
                <span className="text-rose-500">✕</span> {err}
              </p>
            )}
          </div>

          <div className="flex gap-2 justify-end pt-1">
            <button
              onClick={() => { setResetTarget(null); setNewPin(''); setErr(''); setMsg(''); }}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400 hover:text-slate-200"
            >
              Cancel
            </button>
            <button
              onClick={handleResetPin}
              disabled={newPin.length !== 4}
              className="px-4 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-xs font-semibold transition-colors"
            >
              Set PIN
            </button>
          </div>
        </div>
      )}

      {/* Users Table */}
      {loading ? (
        <div className="text-xs text-slate-400 text-center py-8">Loading…</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-[10px] text-slate-500 border-b border-slate-800">
                <th className="text-left pb-2 font-semibold">USER ID</th>
                <th className="text-left pb-2 font-semibold">NAME</th>
                <th className="text-left pb-2 font-semibold">ROLE</th>
                <th className="text-left pb-2 font-semibold">PHONE (ENCRYPTED)</th>
                <th className="text-left pb-2 font-semibold">STATUS</th>
                <th className="text-right pb-2 font-semibold">ACTIONS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {users.map(u => (
                <tr key={u.user_id} className="hover:bg-slate-800/30 transition-colors">
                  <td className="py-2 text-cyan-300 font-bold">{u.user_id}</td>
                  <td className="py-2 text-slate-200">{u.full_name}</td>
                  <td className="py-2">
                    {(() => {
                      const effectiveRole = u.role || (String(u.user_id || '').startsWith('MR-') ? 'medical_rep' : 'field_operator');
                      return (
                        <span className={`px-1.5 py-0.5 rounded border text-[10px] font-semibold ${ROLE_COLORS[effectiveRole] || 'text-slate-400 border-slate-700'}`}>
                          {ROLE_OPTIONS.find(r => r.value === effectiveRole)?.label || effectiveRole}
                        </span>
                      );
                    })()}
                  </td>
                  <td className="py-2 text-slate-300">
                    {u.phone_masked ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 border border-slate-700 text-[11px] font-mono text-emerald-300" title="Encrypted at rest">
                        🔒 {u.phone_masked}
                      </span>
                    ) : (
                      <span className="text-[10px] text-slate-500">—</span>
                    )}
                  </td>
                  <td className="py-2">
                    <StatusBadge ok={u.is_active !== false} label={u.is_active !== false ? 'ACTIVE' : 'INACTIVE'} />
                  </td>
                  <td className="py-2 text-right space-x-1">
                    <button
                      onClick={() => { setResetTarget(u); setEditTarget(null); setMsg(''); setErr(''); }}
                      className="px-2 py-1 rounded-lg bg-violet-900/40 border border-violet-700 text-violet-300 text-[10px] hover:bg-violet-800/40 font-semibold"
                      title="Reset PIN"
                    >
                      <KeyRound className="w-3 h-3 inline" /> PIN
                    </button>
                    <button
                      onClick={() => {
                        setEditTarget(u);
                        setEditForm({ full_name: u.full_name, role: u.role, preferred_language: u.preferred_language || 'English' });
                        setResetTarget(null);
                        setMsg(''); setErr('');
                      }}
                      className="px-2 py-1 rounded-lg bg-sky-900/40 border border-sky-700 text-sky-300 text-[10px] hover:bg-sky-800/40 font-semibold"
                      title="Edit user"
                    >
                      <Pencil className="w-3 h-3 inline" /> Edit
                    </button>
                    {u.user_id !== currentUser.user_id && (
                      <button
                        onClick={() => handleToggleStatus(u)}
                        className={`px-2 py-1 rounded-lg text-[10px] font-semibold border ${
                          u.is_active !== false
                            ? 'bg-rose-900/40 border-rose-700 text-rose-300 hover:bg-rose-800/40'
                            : 'bg-emerald-900/40 border-emerald-700 text-emerald-300 hover:bg-emerald-800/40'
                        }`}
                      >
                        {u.is_active !== false
                          ? <><UserX className="w-3 h-3 inline" /> Deactivate</>
                          : <><UserCheck className="w-3 h-3 inline" /> Activate</>}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Cities Tab
// ─────────────────────────────────────────────────────────────────────────────

function CitiesTab({ currentUser }) {
  const [cities, setCities] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ city_code: '', city_name: '', state: '' });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const fetchCities = useCallback(async () => {
    const res = await fetch(`/api/v2/cities?actor_role=${currentUser.role}`);
    if (res.ok) setCities(await res.json());
  }, [currentUser.role]);

  useEffect(() => { fetchCities(); }, [fetchCities]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    const res = await fetch(
      `/api/v2/cities?actor_id=${currentUser.user_id}&actor_role=${currentUser.role}`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(form) }
    );
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
    setMsg(`City ${data.city_code} — ${data.city_name} created.`);
    setForm({ city_code: '', city_name: '', state: '' });
    setShowForm(false);
    fetchCities();
  };

  return (
    <div className="space-y-4">
      {msg && <p className="rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}
      {err && <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      <div className="flex justify-between items-center">
        <span className="text-xs text-slate-400 font-mono">{cities.length} cities</span>
        <button onClick={() => setShowForm(v => !v)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold">
          <Plus className="w-3.5 h-3.5" /> Add City
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="rounded-xl border border-slate-700 bg-slate-900/80 p-4 space-y-3">
          <div className="grid grid-cols-3 gap-3">
            <InputField label="City Code (2-5 caps)" value={form.city_code}
              onChange={e => setForm(f => ({ ...f, city_code: e.target.value.toUpperCase() }))} placeholder="e.g. HYD" />
            <InputField label="City Name" value={form.city_name}
              onChange={e => setForm(f => ({ ...f, city_name: e.target.value }))} placeholder="e.g. Hyderabad" />
            <InputField label="State" value={form.state}
              onChange={e => setForm(f => ({ ...f, state: e.target.value }))} placeholder="e.g. Telangana" />
          </div>
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => setShowForm(false)}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400">Cancel</button>
            <button type="submit"
              className="px-4 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold">Create</button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-3 gap-3">
        {cities.map(c => (
          <div key={c.city_code} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 space-y-1">
            <div className="flex items-center gap-2">
              <Building2 className="w-3.5 h-3.5 text-cyan-400" />
              <span className="font-mono font-bold text-cyan-300 text-sm">{c.city_code}</span>
            </div>
            <div className="text-xs text-slate-200 font-semibold">{c.city_name}</div>
            {c.state && <div className="text-[10px] text-slate-500">{c.state}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Locations Tab
// ─────────────────────────────────────────────────────────────────────────────

function LocationsTab({ currentUser }) {
  const isAdmin = currentUser?.role === 'admin';
  const [locations, setLocations] = useState([]);
  const [cities, setCities] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ city_code: '', location_name: '', location_type: 'Cold Room' });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [filterCity, setFilterCity] = useState('');

  const fetchAll = useCallback(async () => {
    const [lr, cr] = await Promise.all([
      fetch(`/api/v2/locations?actor_role=${currentUser.role}`),
      fetch(`/api/v2/cities?actor_role=${currentUser.role}`),
    ]);
    if (lr.ok) setLocations(await lr.json());
    if (cr.ok) setCities(await cr.json());
  }, [currentUser.role]);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    if (!form.city_code) { setErr('Please select a city.'); return; }
    if (!form.location_name.trim()) { setErr('Location name is required.'); return; }
    const res = await fetch(
      `/api/v2/locations?actor_id=${currentUser.user_id}&actor_role=${currentUser.role}`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(form) }
    );
    const data = await res.json();
    if (!res.ok) { setErr(data.detail || 'Failed.'); return; }
    setMsg(`Location ${data.location_id} — "${data.location_name}" created successfully.`);
    setForm({ city_code: '', location_name: '', location_type: 'Cold Room' });
    setShowForm(false);
    fetchAll();
  };

  const filtered = filterCity ? locations.filter(l => l.city_code === filterCity) : locations;

  return (
    <div className="space-y-4">
      {msg && <p className="rounded-lg border border-emerald-800 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-400">{msg}</p>}
      {err && <p className="rounded-lg border border-rose-800 bg-rose-950/50 px-3 py-2 text-xs text-rose-400">{err}</p>}

      {/* Header row */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-400 font-mono">{filtered.length} of {locations.length} locations</span>
          {/* City filter */}
          <select
            value={filterCity}
            onChange={e => setFilterCity(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-800 px-2 py-1 text-xs text-slate-300 outline-none focus:border-sky-500"
          >
            <option value="">All cities</option>
            {cities.map(c => (
              <option key={c.city_code} value={c.city_code}>{c.city_code} — {c.city_name}</option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2">
          <button onClick={fetchAll} className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          {isAdmin && (
            <button
              onClick={() => { setShowForm(v => !v); setMsg(''); setErr(''); }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold"
            >
              <Plus className="w-3.5 h-3.5" />
              {showForm ? 'Cancel' : 'Add Location'}
            </button>
          )}
        </div>
      </div>

      {/* Add Location form — admin only */}
      {isAdmin && showForm && (
        <form onSubmit={handleCreate} className="rounded-xl border border-emerald-800/60 bg-slate-900/80 p-4 space-y-3">
          <div className="flex items-center gap-2 pb-1 border-b border-slate-800">
            <MapPin className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-xs font-semibold text-slate-200">New Location</span>
            <span className="text-[10px] text-slate-500 font-mono ml-auto">
              ID preview: LOC-{form.city_code || 'XXX'}-##
            </span>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <SelectField
              label="City *"
              value={form.city_code}
              options={[
                { value: '', label: '— Select City —' },
                ...cities.map(c => ({ value: c.city_code, label: `${c.city_code} — ${c.city_name}` })),
              ]}
              onChange={e => setForm(f => ({ ...f, city_code: e.target.value }))}
            />
            <InputField
              label="Location Name *"
              value={form.location_name}
              onChange={e => setForm(f => ({ ...f, location_name: e.target.value }))}
              placeholder="e.g. Kukatpally Cold Room"
            />
            <SelectField
              label="Location Type"
              value={form.location_type}
              options={['Cold Room', 'Warehouse', 'Transit Hub', 'Last Mile', 'Distribution Centre'].map(t => ({ value: t, label: t }))}
              onChange={e => setForm(f => ({ ...f, location_type: e.target.value }))}
            />
          </div>
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => setShowForm(false)}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-400 hover:text-slate-200">
              Cancel
            </button>
            <button type="submit"
              className="px-4 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold">
              Create Location
            </button>
          </div>
        </form>
      )}

      {/* Locations table */}
      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-xs font-mono">
          <thead className="bg-slate-900/80">
            <tr className="text-[10px] text-slate-500 border-b border-slate-800">
              <th className="text-left px-3 py-2 font-semibold">LOCATION ID</th>
              <th className="text-left px-3 py-2 font-semibold">NAME</th>
              <th className="text-left px-3 py-2 font-semibold">CITY</th>
              <th className="text-left px-3 py-2 font-semibold">TYPE</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {filtered.length === 0 && (
              <tr>
                <td colSpan={4} className="py-8 text-center text-slate-500">No locations found.</td>
              </tr>
            )}
            {filtered.map(l => (
              <tr key={l.location_id} className="hover:bg-slate-800/30 transition-colors">
                <td className="px-3 py-2 text-cyan-300 font-bold">{l.location_id}</td>
                <td className="px-3 py-2 text-slate-200">{l.location_name}</td>
                <td className="px-3 py-2 text-slate-400">{l.city_code}</td>
                <td className="px-3 py-2">
                  <span className="px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] text-slate-300">
                    {l.location_type}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Products Tab
// ─────────────────────────────────────────────────────────────────────────────

const STORAGE_OPTIONS = [
  { value: '2–8°C',   label: '2–8°C (Refrigerated)' },
  { value: '-20°C',   label: '-20°C (Frozen)' },
  { value: '15–25°C', label: '15–25°C (Room Temperature)' },
  { value: '-70°C',   label: '-70°C (Ultra-Cold)' },
];

const UNIT_OPTIONS = [
  { value: 'vials',   label: 'Vials' },
  { value: 'pens',    label: 'Pens' },
  { value: 'boxes',   label: 'Boxes' },
  { value: 'tablets', label: 'Tablets' },
  { value: 'ampoules',label: 'Ampoules' },
  { value: 'sachets', label: 'Sachets' },
];

const EMPTY_FORM = {
  product_name: '',
  storage_condition: '2–8°C',
  default_unit: 'vials',
  product_type: '',
  description: '',
  low_stock_threshold: 50,
};

function ProductsTab({ currentUser }) {
  const isAdmin = currentUser?.role === 'admin';
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadProducts = useCallback(() => {
    setLoading(true);
    fetch(`/api/v2/products?actor_role=${currentUser.role}`)
      .then(r => r.ok ? r.json() : [])
      .then(data => { setProducts(data); setLoading(false); })
      .catch(() => setLoading(false));
  }, [currentUser.role]);

  useEffect(() => { loadProducts(); }, [loadProducts]);

  const handleAdd = async (e) => {
    e.preventDefault();
    setErr(''); setMsg('');
    if (!form.product_name.trim()) { setErr('Product name is required.'); return; }
    setSaving(true);
    try {
      const res = await fetch('/api/v2/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          actor_id: currentUser.user_id,
          actor_role: currentUser.role,
          ...form,
          low_stock_threshold: Number(form.low_stock_threshold) || 50,
        }),
      });
      const data = await res.json();
      if (!res.ok) { setErr(data.detail || 'Failed to create product.'); return; }
      setMsg(`Product "${data.product_name}" created — ID: ${data.product_id}`);
      setForm(EMPTY_FORM);
      setShowForm(false);
      loadProducts();
    } catch {
      setErr('Network error. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Header row */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-400 font-mono">
          {loading ? 'Loading…' : `${products.length} product${products.length !== 1 ? 's' : ''}`}
        </span>
        <div className="flex items-center gap-2">
          <button onClick={loadProducts} className="p-1.5 rounded-lg border border-slate-700 text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 transition-colors">
            <RefreshCw className="w-3 h-3" />
          </button>
          {isAdmin && (
            <button
              onClick={() => { setShowForm(v => !v); setErr(''); setMsg(''); }}
              className="flex items-center gap-1 px-3 py-1.5 rounded-lg border border-emerald-700 bg-emerald-900/30 text-emerald-300 text-[11px] font-semibold hover:bg-emerald-800/40 transition-colors"
            >
              <Plus className="w-3 h-3" /> Add Product
            </button>
          )}
        </div>
      </div>

      {/* Feedback */}
      {msg && <div className="text-[11px] text-emerald-300 bg-emerald-950/40 border border-emerald-800 rounded-lg px-3 py-2">{msg}</div>}
      {err && <div className="text-[11px] text-rose-300 bg-rose-950/40 border border-rose-800 rounded-lg px-3 py-2">{err}</div>}

      {/* Add Product form */}
      {isAdmin && showForm && (
        <form onSubmit={handleAdd} className="rounded-xl border border-emerald-800/50 bg-slate-900/80 p-4 space-y-3">
          <div className="text-xs font-semibold text-emerald-300 font-mono mb-1">New Product</div>
          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2">
              <InputField
                label="Product Name *"
                value={form.product_name}
                onChange={e => setForm(f => ({ ...f, product_name: e.target.value }))}
                placeholder="e.g. Insulin Pen (100 IU/mL)"
                required
              />
            </div>
            <SelectField
              label="Storage Condition"
              value={form.storage_condition}
              onChange={e => setForm(f => ({ ...f, storage_condition: e.target.value }))}
              options={STORAGE_OPTIONS}
            />
            <SelectField
              label="Default Unit"
              value={form.default_unit}
              onChange={e => setForm(f => ({ ...f, default_unit: e.target.value }))}
              options={UNIT_OPTIONS}
            />
            <InputField
              label="Product Type"
              value={form.product_type}
              onChange={e => setForm(f => ({ ...f, product_type: e.target.value }))}
              placeholder="e.g. Biologic, Vaccine, Small Molecule"
            />
            <InputField
              label="Low Stock Threshold"
              type="number"
              min="0"
              value={form.low_stock_threshold}
              onChange={e => setForm(f => ({ ...f, low_stock_threshold: e.target.value }))}
              placeholder="50"
            />
            <div className="col-span-2">
              <label className="block text-[11px] font-medium text-slate-400 mb-1">Description</label>
              <textarea
                value={form.description}
                onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                rows={2}
                placeholder="Optional product description…"
                className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500 resize-none"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={() => { setShowForm(false); setErr(''); setForm(EMPTY_FORM); }}
              className="px-3 py-1.5 rounded-lg border border-slate-700 text-slate-400 text-[11px] hover:bg-slate-800/60 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg border border-emerald-700 bg-emerald-900/40 text-emerald-300 text-[11px] font-semibold hover:bg-emerald-800/40 disabled:opacity-50 transition-colors"
            >
              {saving ? 'Saving…' : 'Create Product'}
            </button>
          </div>
        </form>
      )}

      {/* Products table */}
      <div className="rounded-xl border border-slate-800 overflow-hidden">
        <table className="w-full text-xs font-mono">
          <thead>
            <tr className="text-[10px] text-slate-500 border-b border-slate-800">
              <th className="text-left px-3 py-2 font-semibold">PRODUCT ID</th>
              <th className="text-left px-3 py-2 font-semibold">NAME</th>
              <th className="text-left px-3 py-2 font-semibold">STORAGE</th>
              <th className="text-left px-3 py-2 font-semibold">UNIT</th>
              <th className="text-left px-3 py-2 font-semibold">LOW STOCK</th>
              <th className="text-left px-3 py-2 font-semibold">TYPE</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {!loading && products.length === 0 && (
              <tr>
                <td colSpan={6} className="py-8 text-center text-slate-500">No products found.</td>
              </tr>
            )}
            {products.map(p => (
              <tr key={p.product_id} className="hover:bg-slate-800/30 transition-colors">
                <td className="px-3 py-2 text-cyan-300 font-bold">{p.product_id}</td>
                <td className="px-3 py-2 text-slate-200">{p.product_name}</td>
                <td className="px-3 py-2 text-slate-400">{p.default_temp_range || p.storage_condition || '—'}</td>
                <td className="px-3 py-2 text-slate-400">{p.default_unit || '—'}</td>
                <td className="px-3 py-2 text-slate-400">{p.low_stock_threshold ?? '—'}</td>
                <td className="px-3 py-2">
                  {p.product_type ? (
                    <span className="px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] text-slate-300">
                      {p.product_type}
                    </span>
                  ) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Main AdminPanel
// ─────────────────────────────────────────────────────────────────────────────

const ADMIN_TABS = [
  { id: 'users',     label: 'Users',     icon: Users,    adminOnly: true },
  { id: 'cities',    label: 'Cities',    icon: Building2, adminOnly: true },
  { id: 'locations', label: 'Locations', icon: MapPin,   adminOnly: false },
  { id: 'products',  label: 'Products',  icon: Package,  adminOnly: false },
];

export default function AdminPanel({ currentUser }) {
  const isAdmin = currentUser?.role === 'admin';
  const defaultTab = isAdmin ? 'users' : 'locations';
  const [activeTab, setActiveTab] = useState(defaultTab);

  const visibleTabs = ADMIN_TABS.filter(t => !t.adminOnly || isAdmin);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/60 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-slate-900/60">
        <div className="flex items-center gap-2">
          <Building2 className="w-4 h-4 text-cyan-400" />
          <span className="text-sm font-mono font-bold text-slate-200">Admin Panel</span>
        </div>
        {!isAdmin && (
          <span className="text-[10px] text-slate-500 font-mono px-2 py-0.5 rounded border border-slate-700">
            Read-only: {currentUser?.role}
          </span>
        )}
        {isAdmin && (
          <span className="text-[10px] text-rose-400 font-mono px-2 py-0.5 rounded border border-rose-800 bg-rose-950/40">
            System Admin
          </span>
        )}
      </div>

      {/* Sub-tabs */}
      <div className="flex border-b border-slate-800 bg-slate-900/40 px-4 gap-1 pt-2">
        {visibleTabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`flex items-center gap-1.5 px-3 py-2 text-[11px] font-mono font-semibold rounded-t-lg border-t border-l border-r whitespace-nowrap transition-colors ${
              activeTab === id
                ? 'bg-slate-950 border-slate-700 text-cyan-300'
                : 'border-transparent text-slate-500 hover:text-slate-300'
            }`}
          >
            <Icon className="w-3 h-3" />
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="p-4">
        {activeTab === 'users'     && isAdmin && <UsersTab currentUser={currentUser} />}
        {activeTab === 'cities'    && isAdmin && <CitiesTab currentUser={currentUser} />}
        {activeTab === 'locations' && <LocationsTab currentUser={currentUser} />}
        {activeTab === 'products'  && <ProductsTab currentUser={currentUser} />}
      </div>
    </div>
  );
}
