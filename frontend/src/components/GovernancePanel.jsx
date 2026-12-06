import { useState, useEffect } from 'react';
import { ShieldCheck, GitBranch, Users, BarChart3, ChevronDown, ChevronUp, CheckCircle2 } from 'lucide-react';

const TAB_CONFIG = [
  { key: 'versions',     label: 'Agent Versions', icon: GitBranch,    color: 'text-violet-400' },
  { key: 'permissions',  label: 'Permissions',    icon: Users,        color: 'text-emerald-400' },
  { key: 'usage',        label: 'Analytics',      icon: BarChart3,    color: 'text-cyan-400' },
];

const STATUS_STYLES = {
  active:      'bg-emerald-950 text-emerald-400 border-emerald-800',
  deprecated:  'bg-slate-800 text-slate-500 border-slate-700',
  beta:        'bg-amber-950 text-amber-400 border-amber-800',
};

function VersionsTab({ data }) {
  const [expanded, setExpanded] = useState(0);
  const versions = data || [];
  return (
    <div className="space-y-1.5">
      {versions.map((v, i) => (
        <div key={v.version} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
          >
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold font-mono text-violet-300">{v.version}</span>
              <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${STATUS_STYLES[v.status] || STATUS_STYLES.deprecated}`}>
                {v.status}
              </span>
              <span className="text-[9px] text-slate-500">{v.model}</span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <span className="text-[9px] text-slate-500">{v.tools_count} tools · {v.language_count} langs</span>
              {expanded === i ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
            </div>
          </button>
          {expanded === i && (
            <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60">
              <div className="text-[9px] font-mono text-slate-500 mb-1.5">
                Deployed: {v.deployed_at?.slice(0, 10)}
              </div>
              <div className="space-y-0.5">
                {(v.changelog || []).map((entry, j) => (
                  <div key={j} className="flex items-start gap-1.5 text-[10px] text-slate-300">
                    <span className="text-violet-400 mt-0.5 flex-shrink-0">▸</span>
                    {entry}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function PermissionsTab({ data }) {
  const [selectedRole, setSelectedRole] = useState('');
  // permissions is a flat { role: [actions] } dict (no nested "matrix" key)
  const matrix = data || {};
  const roles = Object.keys(matrix).filter(k => Array.isArray(matrix[k]));
  const displayRoles = selectedRole ? [selectedRole] : roles;

  return (
    <div className="space-y-2">
      <div className="flex gap-1 flex-wrap">
        <button
          onClick={() => setSelectedRole('')}
          className={`text-[9px] font-mono px-2 py-0.5 rounded border cursor-pointer transition-colors ${
            !selectedRole ? 'bg-emerald-900/60 border-emerald-700 text-emerald-300' : 'bg-slate-800 border-slate-700 text-slate-400'
          }`}
        >
          All roles
        </button>
        {roles.map(r => (
          <button
            key={r}
            onClick={() => setSelectedRole(selectedRole === r ? '' : r)}
            className={`text-[9px] font-mono px-2 py-0.5 rounded border cursor-pointer transition-colors ${
              selectedRole === r ? 'bg-emerald-900/60 border-emerald-700 text-emerald-300' : 'bg-slate-800 border-slate-700 text-slate-400'
            }`}
          >
            {r}
          </button>
        ))}
      </div>
      <div className="space-y-1.5 max-h-52 overflow-y-auto pr-1">
        {displayRoles.map(role => (
          <div key={role} className="bg-slate-950/60 border border-slate-800 rounded-lg p-2">
            <div className="text-[10px] font-bold font-mono text-emerald-300 mb-1">{role}</div>
            <div className="flex flex-wrap gap-1">
              {(matrix[role] || []).map(action => (
                <span key={action} className="flex items-center gap-0.5 text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                  <CheckCircle2 className="w-2 h-2 text-emerald-500" />
                  {action}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function UsageTab({ data }) {
  if (!data) return <div className="text-xs text-slate-500 py-4 text-center">Loading…</div>;
  const topLangs   = data.top_languages || [];
  const topTools   = data.top_tools || [];

  return (
    <div className="space-y-3">
      {/* Query counts */}
      <div className="grid grid-cols-3 gap-2">
        {[
          { label: 'Today',       value: data.queries_today },
          { label: 'This week',   value: data.queries_this_week },
          { label: 'This month',  value: data.queries_this_month },
        ].map(item => (
          <div key={item.label} className="bg-slate-950/60 border border-slate-800 rounded-lg p-2 text-center">
            <div className="text-base font-bold text-cyan-300 font-mono">{item.value}</div>
            <div className="text-[9px] text-slate-500 font-mono">{item.label}</div>
          </div>
        ))}
      </div>

      {/* Latency */}
      <div className="flex gap-2">
        <div className="flex-1 bg-slate-950/60 border border-slate-800 rounded-lg p-2 text-center">
          <div className="text-sm font-bold text-emerald-300 font-mono">{data.avg_latency_ms} ms</div>
          <div className="text-[9px] text-slate-500 font-mono">Avg latency</div>
        </div>
        <div className="flex-1 bg-slate-950/60 border border-slate-800 rounded-lg p-2 text-center">
          <div className="text-sm font-bold text-amber-300 font-mono">{data.p95_latency_ms} ms</div>
          <div className="text-[9px] text-slate-500 font-mono">p95 latency</div>
        </div>
        <div className="flex-1 bg-slate-950/60 border border-slate-800 rounded-lg p-2 text-center">
          <div className="text-sm font-bold text-rose-300 font-mono">{data.safety_blocks_today}</div>
          <div className="text-[9px] text-slate-500 font-mono">Safety blocks</div>
        </div>
      </div>

      {/* Top languages */}
      <div>
        <div className="text-[9px] font-mono text-cyan-400 uppercase tracking-wider mb-1">Top Languages</div>
        <div className="space-y-1">
          {topLangs.slice(0, 4).map(l => (
            <div key={l.language} className="flex items-center gap-2">
              <div className="text-[10px] font-mono text-slate-300 w-24 truncate">{l.language}</div>
              <div className="flex-1 bg-slate-800 rounded-full h-1.5">
                <div className="bg-cyan-500 h-1.5 rounded-full" style={{ width: `${l.share_pct}%` }} />
              </div>
              <div className="text-[9px] text-slate-400 font-mono">{l.share_pct}%</div>
            </div>
          ))}
        </div>
      </div>

      {/* Top tools */}
      <div>
        <div className="text-[9px] font-mono text-violet-400 uppercase tracking-wider mb-1">Top Tools Today</div>
        <div className="flex flex-wrap gap-1">
          {topTools.slice(0, 5).map(t => (
            <span key={t.tool} className="text-[9px] font-mono px-2 py-0.5 rounded bg-violet-950/60 border border-violet-800 text-violet-300">
              {t.tool} <span className="text-slate-400">× {t.calls_today}</span>
            </span>
          ))}
        </div>
      </div>

      {/* Quota */}
      {data.quota && (
        <div>
          <div className="text-[9px] font-mono text-slate-500 uppercase tracking-wider mb-1">Daily Quota</div>
          <div className="bg-slate-800 rounded-full h-2">
            <div
              className="bg-gradient-to-r from-cyan-500 to-violet-500 h-2 rounded-full"
              style={{ width: `${data.quota.used_pct}%` }}
            />
          </div>
          <div className="text-[9px] font-mono text-slate-500 mt-0.5">
            {data.quota.used_today} / {data.quota.daily_limit} queries ({data.quota.used_pct}%)
          </div>
        </div>
      )}
    </div>
  );
}

export default function GovernancePanel() {
  const [activeTab, setActiveTab] = useState('versions');
  const [summary, setSummary]     = useState(null);

  useEffect(() => {
    fetch('/api/governance/summary').then(r => r.json()).then(setSummary).catch(() => {});
  }, []);

  const currentVersion = summary?.current_version;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <ShieldCheck className="w-4 h-4 text-violet-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Central Governance
          </h3>
        </div>
        <div className="flex items-center gap-2">
          {currentVersion && (
            <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-violet-950 text-violet-400 border border-violet-800">
              {currentVersion.version} · {currentVersion.model}
            </span>
          )}
          {summary?.usage_stats && (
            <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
              {summary.usage_stats.queries_today} queries today
            </span>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1">
        {TAB_CONFIG.map(tab => {
          const Icon = tab.icon;
          const active = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[10px] font-mono transition-colors cursor-pointer ${
                active
                  ? 'bg-violet-900/60 border border-violet-700/50 text-violet-200'
                  : 'bg-slate-800/60 border border-slate-700/40 text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className={`w-3 h-3 ${active ? tab.color : ''}`} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab content */}
      <div className="max-h-72 overflow-y-auto pr-1">
        {activeTab === 'versions'    && <VersionsTab    data={summary?.agent_versions} />}
        {activeTab === 'permissions' && <PermissionsTab data={summary?.permissions} />}
        {activeTab === 'usage'       && <UsageTab       data={summary?.usage_stats} />}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>Gemini Enterprise · Admin controls · Usage analytics · Agent versioning</span>
        <span className="text-violet-400">IT &amp; compliance</span>
      </div>
    </div>
  );
}
