import { useState, useEffect } from 'react';
import { Building2, Package, Ticket, Users, ShieldAlert, ChevronDown, ChevronUp, RefreshCw } from 'lucide-react';

const STATUS_COLORS = {
  ON_HOLD:               'bg-red-950 text-red-400 border-red-800',
  PENDING_RELEASE:       'bg-amber-950 text-amber-400 border-amber-800',
  RELEASED:              'bg-emerald-950 text-emerald-400 border-emerald-800',
  IN_PROGRESS:           'bg-blue-950 text-blue-400 border-blue-800',
  OPEN:                  'bg-rose-950 text-rose-400 border-rose-800',
  PENDING_APPROVAL:      'bg-amber-950 text-amber-400 border-amber-800',
  FOLLOW_UP_PENDING:     'bg-amber-950 text-amber-400 border-amber-800',
  PV_CASE_FILED:         'bg-violet-950 text-violet-400 border-violet-800',
  ORDER_CONFIRMED:       'bg-emerald-950 text-emerald-400 border-emerald-800',
  UNDER_TRIAGE:          'bg-rose-950 text-rose-400 border-rose-800',
  SUBMITTED_TO_CDSCO:    'bg-blue-950 text-blue-400 border-blue-800',
  DRAFT_PENDING_SAFETY_TRIAGE: 'bg-amber-950 text-amber-400 border-amber-800',
};
const DEFAULT_STATUS = 'bg-slate-800 text-slate-400 border-slate-700';

const TAB_CONFIG = [
  { key: 'wms',     label: 'WMS / AlloyDB',     icon: Package,     color: 'text-cyan-400' },
  { key: 'tickets', label: 'Jira / ServiceNow',  icon: Ticket,      color: 'text-blue-400' },
  { key: 'crm',     label: 'Salesforce CRM',     icon: Users,       color: 'text-emerald-400' },
  { key: 'pv',      label: 'PV Case DB',         icon: ShieldAlert, color: 'text-rose-400' },
];

function StatusBadge({ status }) {
  const cls = STATUS_COLORS[status] || DEFAULT_STATUS;
  return (
    <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${cls}`}>
      {status?.replace(/_/g, ' ')}
    </span>
  );
}

function WmsTab({ data, loading }) {
  const [expanded, setExpanded] = useState(null);
  if (loading) return <div className="text-xs text-slate-500 py-4 text-center">Loading…</div>;
  const holds = data?.holds || [];
  const inventory = data?.inventory || [];
  return (
    <div className="space-y-3">
      <div>
        <div className="text-[10px] font-mono text-cyan-400 uppercase tracking-wider mb-1.5">
          Active Holds ({holds.length})
        </div>
        <div className="space-y-1.5">
          {holds.map((h, i) => (
            <div key={h.hold_id} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
              <button
                onClick={() => setExpanded(expanded === `hold-${i}` ? null : `hold-${i}`)}
                className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
              >
                <div>
                  <div className="text-[11px] font-bold font-mono text-cyan-300">{h.hold_id}</div>
                  <div className="text-[10px] text-slate-400">{h.batch_id} · {h.hub}</div>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <StatusBadge status={h.status} />
                  {expanded === `hold-${i}` ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
                </div>
              </button>
              {expanded === `hold-${i}` && (
                <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60 space-y-1">
                  <div className="text-[10px] text-slate-300"><span className="text-slate-500">Reason:</span> {h.reason}</div>
                  <div className="text-[10px] text-slate-400"><span className="text-slate-500">Qty held:</span> {h.quantity_held?.toLocaleString()} units</div>
                  <div className="text-[10px] text-slate-400"><span className="text-slate-500">By:</span> {h.initiated_by}</div>
                  <div className="text-[10px] font-mono text-slate-500">AlloyDB table: {h.alloydb_table}</div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
      <div>
        <div className="text-[10px] font-mono text-cyan-400 uppercase tracking-wider mb-1.5">
          Inventory Snapshot ({inventory.length} hubs)
        </div>
        <div className="space-y-1">
          {inventory.map((inv, i) => (
            <div key={i} className="flex items-center justify-between bg-slate-950/60 border border-slate-800/60 rounded-lg px-2.5 py-1.5">
              <div>
                <div className="text-[10px] font-mono text-cyan-300">{inv.hub}</div>
                <div className="text-[9px] text-slate-500">{inv.batch_id} · {inv.temp_zone}</div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-slate-200 font-bold">{inv.quantity?.toLocaleString()}</span>
                <StatusBadge status={inv.status} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function TicketsTab({ data, loading }) {
  const [expanded, setExpanded] = useState(null);
  if (loading) return <div className="text-xs text-slate-500 py-4 text-center">Loading…</div>;
  const tickets = data?.tickets || [];
  return (
    <div className="space-y-1.5">
      {tickets.map((t, i) => (
        <div key={t.ticket_id} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-[9px] font-mono px-1 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800">{t.system}</span>
                <span className="text-[11px] font-bold font-mono text-blue-300">{t.ticket_id}</span>
              </div>
              <div className="text-[10px] text-slate-300 truncate mt-0.5">{t.summary}</div>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 ml-2">
              <StatusBadge status={t.status} />
              {expanded === i ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
            </div>
          </button>
          {expanded === i && (
            <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60 space-y-1">
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Type:</span> {t.type}</div>
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Priority:</span> {t.priority}</div>
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Assignee:</span> {t.assignee}</div>
              {t.linked_deviation && (
                <div className="text-[10px] font-mono text-violet-400">Linked: {t.linked_deviation}</div>
              )}
              <div className="text-[9px] text-slate-500">Updated: {t.updated_at?.slice(0, 16).replace('T', ' ')}</div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function CrmTab({ data, loading }) {
  const [expanded, setExpanded] = useState(null);
  if (loading) return <div className="text-xs text-slate-500 py-4 text-center">Loading…</div>;
  const records = data?.records || [];
  return (
    <div className="space-y-1.5">
      {records.map((r, i) => (
        <div key={r.case_id} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-[9px] font-mono px-1 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">{r.type}</span>
              </div>
              <div className="text-[10px] text-slate-300 mt-0.5">{r.rep_name} · {r.region}</div>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 ml-2">
              <StatusBadge status={r.status} />
              {expanded === i ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
            </div>
          </button>
          {expanded === i && (
            <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60 space-y-1">
              <div className="text-[10px] text-slate-300"><span className="text-slate-500">HCP:</span> {r.hcp_name}</div>
              <div className="text-[10px] text-slate-300"><span className="text-slate-500">Institution:</span> {r.institution}</div>
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Outcome:</span> {r.outcome}</div>
              {r.follow_up && (
                <div className="text-[10px] text-amber-400"><span className="text-slate-500">Follow-up:</span> {r.follow_up}</div>
              )}
              <div className="text-[9px] text-slate-500">Visit: {r.visit_date} · {r.case_id}</div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function PvTab({ data, loading }) {
  const [expanded, setExpanded] = useState(null);
  if (loading) return <div className="text-xs text-slate-500 py-4 text-center">Loading…</div>;
  const cases = data?.cases || [];
  return (
    <div className="space-y-1.5">
      {cases.map((c, i) => (
        <div key={c.case_id} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
          >
            <div className="min-w-0">
              <div className="text-[11px] font-bold font-mono text-rose-300">{c.case_id}</div>
              <div className="text-[10px] text-slate-300 truncate">{c.symptom}</div>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 ml-2">
              <StatusBadge status={c.status} />
              {expanded === i ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
            </div>
          </button>
          {expanded === i && (
            <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60 space-y-1">
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Product:</span> {c.product} ({c.batch_id})</div>
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Priority:</span> {c.safety_priority?.replace(/_/g, ' ')}</div>
              <div className="text-[10px] text-slate-400"><span className="text-slate-500">Reporter:</span> {c.reporter} · {c.detected_language}</div>
              {c.meddra_term && (
                <div className="text-[10px] font-mono text-rose-400">MedDRA: {c.meddra_term} ({c.meddra_code})</div>
              )}
              <div className="text-[10px] text-amber-400 italic">{c.regulatory_timeline}</div>
              <div className="text-[10px] text-slate-300 mt-1 leading-relaxed">{c.narrative}</div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

export default function EnterpriseSystemsPanel() {
  const [activeTab, setActiveTab] = useState('wms');
  const [summary, setSummary] = useState(null);
  const [tabData, setTabData] = useState({});
  const [loading, setLoading] = useState({});

  useEffect(() => {
    fetch('/api/enterprise/summary').then(r => r.json()).then(setSummary).catch(() => {});
  }, []);

  useEffect(() => {
    if (tabData[activeTab]) return;
    const urls = {
      wms:     ['/api/enterprise/wms/holds', '/api/enterprise/wms/inventory'],
      tickets: ['/api/enterprise/tickets'],
      crm:     ['/api/enterprise/crm'],
      pv:      ['/api/enterprise/pv-cases'],
    };
    let cancelled = false;
    const tab = activeTab;
    // Start loading via microtask to satisfy react-hooks/set-state-in-effect
    const fetchData = async () => {
      if (cancelled) return;
      setLoading(prev => ({ ...prev, [tab]: true }));
      try {
        const results = await Promise.all(
          (urls[tab] || []).map(u => fetch(u).then(r => r.json()))
        );
        if (!cancelled) {
          const merged = results.reduce((acc, r) => ({ ...acc, ...r }), {});
          setTabData(prev => ({ ...prev, [tab]: merged }));
        }
      } catch {
        if (!cancelled) setTabData(prev => ({ ...prev, [tab]: {} }));
      } finally {
        if (!cancelled) setLoading(prev => ({ ...prev, [tab]: false }));
      }
    };
    // queueMicrotask defers setState out of the synchronous effect body
    queueMicrotask(fetchData);
    return () => { cancelled = true; };
  }, [activeTab, tabData]);

  const handleRefresh = () => {
    setTabData(prev => ({ ...prev, [activeTab]: undefined }));
    setSummary(null);
    fetch('/api/enterprise/summary').then(r => r.json()).then(setSummary).catch(() => {});
  };

  const SUMMARY_BADGES = [
    { label: 'Holds',   value: summary?.wms_holds,     color: 'bg-red-950 text-red-400 border-red-800' },
    { label: 'Tickets', value: summary?.open_tickets,  color: 'bg-blue-950 text-blue-400 border-blue-800' },
    { label: 'CRM',     value: summary?.crm_records,   color: 'bg-emerald-950 text-emerald-400 border-emerald-800' },
    { label: 'PV',      value: summary?.pv_cases,      color: 'bg-rose-950 text-rose-400 border-rose-800' },
  ];

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <Building2 className="w-4 h-4 text-indigo-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Enterprise Systems
          </h3>
          <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-500 border border-slate-700">
            mocked
          </span>
        </div>
        <div className="flex items-center gap-2">
          {SUMMARY_BADGES.map(b => (
            <span key={b.label} className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${b.color}`}>
              {b.value ?? '…'} {b.label}
            </span>
          ))}
          <button
            onClick={handleRefresh}
            className="p-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 transition-colors cursor-pointer"
          >
            <RefreshCw className="w-3 h-3" />
          </button>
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
                  ? 'bg-indigo-900/60 border border-indigo-700/50 text-indigo-200'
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
        {activeTab === 'wms'     && <WmsTab     data={tabData.wms}     loading={!!loading.wms} />}
        {activeTab === 'tickets' && <TicketsTab data={tabData.tickets} loading={!!loading.tickets} />}
        {activeTab === 'crm'     && <CrmTab     data={tabData.crm}     loading={!!loading.crm} />}
        {activeTab === 'pv'      && <PvTab      data={tabData.pv}      loading={!!loading.pv} />}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>WMS/AlloyDB · Jira · ServiceNow · Salesforce CRM · PV Case DB</span>
        <span className="text-indigo-400">Mock data · Pub/Sub fanout wired</span>
      </div>
    </div>
  );
}
