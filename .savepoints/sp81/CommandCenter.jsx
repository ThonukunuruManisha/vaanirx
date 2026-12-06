import { useState, useEffect } from 'react';
import {
  Activity,
  Clock,
  CheckCircle2,
  AlertTriangle,
  BookOpen,
  FileText,
  KeyRound,
  RotateCcw,
  ShieldCheck,
  Database,
  Building2,
  Layers,
  Link2,
  ShieldAlert,
  ScrollText,
  IndianRupee,
  PlayCircle,
  Brain,
  GitMerge,
} from 'lucide-react';
import KnowledgeCapture from './KnowledgeCapture';
import ChangeApprovalPanel from './ChangeApprovalPanel';
import ScannedDocsPanel from './ScannedDocsPanel';
import EnterpriseSystemsPanel from './EnterpriseSystemsPanel';
import CloudLoggingPanel from './CloudLoggingPanel';
import ConnectorsPanel from './ConnectorsPanel';
import GovernancePanel from './GovernancePanel';
import ShiftSummaryPanel from './ShiftSummaryPanel';
import CostPanel from './CostPanel';
import ROIPanel from './ROIPanel';
import DemoScriptPanel from './DemoScriptPanel';

const LANG_COLORS = {
  'Telugu + English': 'bg-indigo-500',
  'Hindi':            'bg-emerald-500',
  'Tamil':            'bg-amber-500',
  'English':          'bg-cyan-500',
  'Kannada':          'bg-rose-500',
  'Malayalam':        'bg-violet-500',
  'Marathi':          'bg-orange-500',
  'Bengali':          'bg-teal-500',
  'Gujarati':         'bg-pink-500',
  'Punjabi':          'bg-lime-500',
  'Odia':             'bg-sky-500',
  'Assamese':         'bg-fuchsia-500',
  'Urdu':             'bg-red-500',
};

const LANG_SHORT = {
  'Telugu + English': 'TE',
  'Hindi':  'HI',
  'Tamil':  'TA',
  'English':'EN',
  'Kannada':'KA',
  'Malayalam':'ML',
  'Marathi':'MR',
  'Bengali':'BN',
  'Gujarati':'GU',
  'Punjabi':'PA',
  'Odia':  'OR',
  'Assamese':'AS',
  'Urdu':  'UR',
};

const TABS = [
  { id: 'live',        label: 'Live Session',    icon: Activity },
  { id: 'enterprise',  label: 'Enterprise',      icon: Building2 },
  { id: 'documents',   label: 'Documents',       icon: FileText },
  { id: 'connectors',  label: 'Connectors',      icon: Link2 },
  { id: 'approvals',   label: 'Approvals',       icon: ShieldAlert },
  { id: 'governance',  label: 'Governance',      icon: Layers },
  { id: 'logs',        label: 'Cloud Logs',      icon: ScrollText },
  { id: 'knowledge',   label: 'Knowledge',       icon: Brain },
  { id: 'shift',       label: 'Shift Summary',   icon: GitMerge },
  { id: 'cost',        label: 'Cost & ROI',      icon: IndianRupee },
  { id: 'demo',        label: 'Demo Script',     icon: PlayCircle },
];

export default function CommandCenter({
  transcriptList = [],
  citations = [],
  actions = [],
  pendingAction = null,
  onUndoAction,
  kpiData = {},
  liveBatches = [],
  liveInventory = [],
  addenda = [],
  onAddendaUpdate,
  changeRequests = [],
  onChangeRequestsUpdate,
  languageCounts = {},
  detectedLanguage = 'English',
  shiftSummary = null,
  lastWsEvent = null,
}) {
  const [activeTab, setActiveTab] = useState('live');
  const [undoCountdown, setUndoCountdown] = useState(60);

  useEffect(() => {
    if (!pendingAction?.undo_window_seconds) return;
    const startSeconds = pendingAction.undo_window_seconds;
    const initTimer = setTimeout(() => setUndoCountdown(startSeconds), 0);
    let count = startSeconds;
    const timer = setInterval(() => {
      count -= 1;
      setUndoCountdown(count);
      if (count <= 0) clearInterval(timer);
    }, 1000);
    return () => {
      clearTimeout(initTimer);
      clearInterval(timer);
    };
  }, [pendingAction]);

  // Badge counts for tab indicators
  const pendingApprovals = changeRequests.filter(r =>
    r.status === 'PENDING_QA_APPROVAL' || r.status === 'AWAITING_VERBAL_YES'
  ).length;
  const pendingAddenda = addenda.filter(a => a.status === 'PENDING_QA_REVIEW').length;

  return (
    <div className="flex flex-col h-full bg-slate-950">

      {/* ── KPI Strip (always visible) ── */}
      <div className="flex-shrink-0 grid grid-cols-4 gap-3 p-4 pb-0">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Queries Today</div>
          <div className="text-xl font-bold text-white mt-1 flex items-center justify-between">
            <span>{kpiData.queriesToday || 148}</span>
            <Activity className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-[10px] text-emerald-400 mt-1 font-mono">↑ 12% vs yesterday</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Avg First Audio</div>
          <div className="text-xl font-bold text-emerald-400 mt-1 flex items-center justify-between">
            <span>{kpiData.avgFirstAudio || '640 ms'}</span>
            <Clock className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-[10px] text-slate-400 mt-1 font-mono">Gemini Live Native Audio</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Actions Done</div>
          <div className="text-xl font-bold text-white mt-1 flex items-center justify-between">
            <span>{actions.length || 18}</span>
            <CheckCircle2 className="w-4 h-4 text-teal-400" />
          </div>
          <div className="text-[10px] text-teal-400 mt-1 font-mono">ALCOA+ Signed</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Need QA Approval</div>
          <div className="text-xl font-bold text-amber-400 mt-1 flex items-center justify-between">
            <span>{pendingAction ? 1 : 0}</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-[10px] text-amber-400 mt-1 font-mono">Target: Priya (QA Lead)</div>
        </div>
      </div>

      {/* ── Tab Bar ── */}
      <div className="flex-shrink-0 flex items-end gap-1 px-4 pt-4 overflow-x-auto border-b border-slate-800">
        {TABS.map(({ id, label, icon: Icon }) => {
          const isActive = activeTab === id;
          const badge = id === 'approvals' ? pendingApprovals
                      : id === 'knowledge' ? pendingAddenda
                      : 0;
          return (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex items-center gap-1.5 px-3 py-2 text-[11px] font-mono font-semibold rounded-t-lg border-t border-l border-r whitespace-nowrap transition-colors cursor-pointer relative ${
                isActive
                  ? 'bg-slate-900 border-slate-700 text-cyan-300'
                  : 'bg-slate-950 border-transparent text-slate-500 hover:text-slate-300 hover:border-slate-800'
              }`}
            >
              <Icon className="w-3 h-3 flex-shrink-0" />
              {label}
              {badge > 0 && (
                <span className="ml-0.5 px-1 py-0.5 rounded-full bg-amber-500 text-[8px] text-black font-bold leading-none">
                  {badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* ── Tab Content ── */}
      <div className="flex-1 overflow-y-auto bg-slate-900">

        {/* TAB: Live Session */}
        {activeTab === 'live' && (
          <div className="p-4 space-y-4">
            {/* Transcript + Sources side by side */}
            <div className="grid grid-cols-12 gap-4 min-h-[420px]">
              {/* Transcript */}
              <div className="col-span-6 bg-slate-950/80 border border-slate-800 rounded-2xl flex flex-col p-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-3">
                  <div className="flex items-center space-x-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 animate-pulse" />
                    <h2 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
                      Live Bilingual Transcript
                    </h2>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                    Te · Hi · Ta · EN
                  </span>
                </div>
                <div className="flex-1 overflow-y-auto space-y-3 pr-1 text-sm">
                  {transcriptList.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-slate-500 text-xs text-center p-6 space-y-2">
                      <Activity className="w-8 h-8 text-slate-700 animate-pulse" />
                      <p>Awaiting speech from field edge...</p>
                    </div>
                  ) : (
                    transcriptList.map((item, idx) => (
                      <div key={idx} className={`p-3 rounded-xl border transition-all ${
                        item.role === 'user'
                          ? 'bg-slate-950/80 border-slate-800 text-slate-100 ml-3'
                          : 'bg-cyan-950/30 border-cyan-800/40 text-cyan-50 mr-3'
                      }`}>
                        <div className="flex items-center justify-between text-[10px] font-mono mb-1.5">
                          <span className={`font-bold uppercase ${item.role === 'user' ? 'text-indigo-400' : 'text-cyan-400'}`}>
                            {item.role === 'user' ? 'Floor Operator' : 'VaaniRx'}
                          </span>
                          <div className="flex items-center space-x-2">
                            {item.language && (
                              <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 text-[9px]">
                                {item.language}
                              </span>
                            )}
                            <span className="text-slate-500">{item.time || 'Live'}</span>
                          </div>
                        </div>
                        <p className="leading-relaxed text-xs whitespace-pre-wrap font-sans">{item.text}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Right: Grounded Sources + Voice e-Sign */}
              <div className="col-span-6 flex flex-col space-y-4">
                {/* Grounded Sources */}
                <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800 mb-3">
                    <div className="flex items-center space-x-2">
                      <BookOpen className="w-4 h-4 text-cyan-400" />
                      <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
                        Grounded Pharma Sources
                      </h3>
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-950/60 text-emerald-400 border border-emerald-800/40">
                      Verified English SOPs
                    </span>
                  </div>
                  <div className="space-y-2.5">
                    {citations.length === 0 ? (
                      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 text-xs text-slate-400 space-y-1">
                        <div className="font-bold text-slate-300 flex items-center gap-1.5">
                          <FileText className="w-3.5 h-3.5 text-cyan-400" />
                          SOP-QA-017 §6.2 & STB-114 Stability Report
                        </div>
                        <p className="text-[11px] text-slate-500">
                          Preloaded: Insulin Glargine Pens (2-8°C, max excursion ≤10°C for 60m).
                        </p>
                      </div>
                    ) : (
                      citations.map((c, i) => (
                        <div key={i} className="p-3 rounded-xl bg-slate-950/90 border border-cyan-800/40 text-xs space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-cyan-300 font-mono text-[11px] flex items-center gap-1">
                              <FileText className="w-3.5 h-3.5" />{c.id}
                            </span>
                            <span className="text-[9px] px-1.5 py-0.5 rounded bg-cyan-900/40 text-cyan-300 border border-cyan-700/40 font-mono">
                              {c.type || 'SOP'}
                            </span>
                          </div>
                          <div className="text-slate-300 text-[11px] font-semibold">{c.title}</div>
                          <p className="text-[10px] text-slate-400 leading-relaxed line-clamp-3">"{c.snippet}"</p>
                        </div>
                      ))
                    )}
                  </div>
                  {citations.length > 0 && (
                    <div className="flex items-center justify-between pt-2 mt-1 border-t border-slate-800/60">
                      <span className="text-[11px] font-mono font-semibold text-emerald-400 flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                        EN → {detectedLanguage}
                      </span>
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                        citations.length >= 4 ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                        : citations.length >= 2 ? 'bg-amber-950 text-amber-400 border-amber-800'
                        : 'bg-slate-800 text-slate-400 border-slate-700'
                      }`}>
                        Confidence: {citations.length >= 4 ? 'high' : citations.length >= 2 ? 'medium' : 'low'} · {citations.length} source{citations.length !== 1 ? 's' : ''}
                      </span>
                    </div>
                  )}
                </div>

                {/* Voice e-Sign */}
                <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 flex-1">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800 mb-3">
                    <div className="flex items-center space-x-2">
                      <KeyRound className="w-4 h-4 text-amber-400" />
                      <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
                        Voice e-Sign & GxP Guardrail
                      </h3>
                    </div>
                    <div className="flex items-center space-x-1.5">
                      <span className="text-[10px] font-mono text-slate-400">PIN 4829</span>
                      <span className={`w-2 h-2 rounded-full ${pendingAction?.pin_verified ? 'bg-emerald-400' : 'bg-amber-400'}`} />
                    </div>
                  </div>
                  {pendingAction ? (
                    <div className="bg-slate-950/90 border border-amber-500/30 rounded-xl p-3 space-y-3">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <ShieldCheck className="w-5 h-5 text-emerald-400" />
                          <div>
                            <div className="text-xs font-bold text-emerald-300">WMS Batch Hold + Deviation Filed</div>
                            <div className="text-[10px] text-slate-400 font-mono">
                              Target: {pendingAction.batch_id} • Dev: {pendingAction.deviation_id}
                            </div>
                          </div>
                        </div>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono font-bold">
                          VERIFIED · PIN 4829
                        </span>
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-[10px] font-mono bg-slate-900/80 p-2 rounded-lg border border-slate-800 text-slate-300">
                        <div>QA Officer: <span className="text-white font-semibold">{pendingAction.qa_alert_sent_to || 'Priya'}</span></div>
                        <div>Audit ID: <span className="text-cyan-400 font-semibold">{pendingAction.audit_entry || 'Audit #A9F3'}</span></div>
                        <div>Standard: <span className="text-teal-400">ALCOA+ Compliant</span></div>
                        <div>Status: <span className="text-amber-400 font-semibold">ON HOLD</span></div>
                      </div>
                      {undoCountdown > 0 && (
                        <div className="flex items-center justify-between pt-1">
                          <div className="text-[11px] text-amber-300/90 flex items-center gap-1.5">
                            <Clock className="w-3.5 h-3.5 animate-spin" />
                            Safety window: <strong className="font-mono text-white">{undoCountdown}s</strong>
                          </div>
                          <button
                            onClick={onUndoAction}
                            className="px-3 py-1.5 rounded-lg bg-rose-600/90 hover:bg-rose-500 text-white text-xs font-bold font-mono transition-colors border border-rose-400 flex items-center gap-1 cursor-pointer active:scale-95"
                          >
                            <RotateCcw className="w-3 h-3" /> Undo within 60s
                          </button>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-3 flex items-center space-x-3 text-slate-400">
                      <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center font-mono text-xs">••••</div>
                      <div>
                        <div className="text-xs font-semibold text-slate-300">Voice PIN Required for GxP Actions</div>
                        <div className="text-[10px] text-slate-500 font-mono">Any batch quarantine or QMS deviation requires verbal PIN '4829'.</div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Firestore + Action Feed */}
            <div className="bg-slate-950/80 border border-slate-800 rounded-2xl p-4 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                <div className="flex items-center space-x-2">
                  <Database className="w-4 h-4 text-cyan-400" />
                  <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
                    Live Firestore Feed & Inventory
                  </h3>
                </div>
                <span className="text-[10px] font-mono text-slate-400">project-50446650-ad20-466e-aea</span>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-slate-900/80 rounded-xl border border-slate-800 p-3 space-y-2">
                  <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 pb-1 border-b border-slate-800/60">
                    <span className="font-bold text-slate-200">Batch Master (Firestore)</span>
                    <span>Hub: Hyderabad</span>
                  </div>
                  {liveBatches.map((b, idx) => (
                    <div key={idx} className="flex items-center justify-between text-xs py-1">
                      <div>
                        <span className="font-mono font-bold text-cyan-300">{b.batch_id}</span>
                        <span className="text-slate-400 text-[11px] ml-2">{b.product}</span>
                      </div>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                        b.status === 'ON HOLD' ? 'bg-rose-950 text-rose-300 border border-rose-800' : 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                      }`}>{b.status}</span>
                    </div>
                  ))}
                </div>
                <div className="bg-slate-900/80 rounded-xl border border-slate-800 p-3 space-y-2">
                  <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 pb-1 border-b border-slate-800/60">
                    <span className="font-bold text-slate-200">Regional Cold Storage Hubs</span>
                    <span>Live Count</span>
                  </div>
                  {liveInventory.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between text-xs py-1">
                      <div className="flex items-center space-x-1.5">
                        <Building2 className="w-3.5 h-3.5 text-slate-500" />
                        <span className="text-slate-200 font-semibold">{item.hub}</span>
                        <span className="text-[10px] text-slate-500">({item.storage_temp})</span>
                      </div>
                      <span className="font-mono text-teal-300 font-semibold">{item.quantity?.toLocaleString()} units</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Event stream */}
              <div className="pt-2">
                <div className="text-[10px] font-mono uppercase text-slate-500 mb-1.5">Recent Event Stream</div>
                <div className="space-y-1.5 max-h-28 overflow-y-auto font-mono text-xs">
                  {actions.map((act, i) => {
                    const lc = LANG_COLORS[act.language] || 'bg-slate-500';
                    const ls = LANG_SHORT[act.language] || act.language?.slice(0, 2).toUpperCase() || 'EN';
                    return (
                      <div key={i} className="flex items-center justify-between p-1.5 rounded bg-slate-900/60 border border-slate-800/60 text-[11px]">
                        <div className="flex items-center space-x-2">
                          <span className={`w-2 h-2 rounded-full flex-shrink-0 ${lc}`} />
                          <span className="text-cyan-300 font-bold">{act.action}</span>
                          <span className="text-slate-400">({act.batch_id || 'System'})</span>
                        </div>
                        <div className="flex items-center space-x-2 text-slate-500">
                          <span className="truncate max-w-[140px]">{act.audit_entry || act.details || 'ALCOA+ Logged'}</span>
                          {act.language && (
                            <span className={`text-[9px] px-1 py-0.5 rounded font-bold text-white ${lc} opacity-90`}>{ls}</span>
                          )}
                          <span className="text-[10px]">{act.timestamp ? act.timestamp.split('T')[1]?.slice(0, 8) : 'Now'}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Language mix bar */}
              {Object.keys(languageCounts).length > 0 && (() => {
                const total = Object.values(languageCounts).reduce((s, n) => s + n, 0);
                const sorted = Object.entries(languageCounts).sort((a, b) => b[1] - a[1]);
                return (
                  <div className="pt-3 border-t border-slate-800/60">
                    <div className="text-[10px] font-mono uppercase text-slate-500 mb-2">Language Mix (This Session)</div>
                    <div className="flex rounded-lg overflow-hidden h-5 w-full">
                      {sorted.map(([lang, count]) => {
                        const pct = Math.round((count / total) * 100);
                        return (
                          <div key={lang} style={{ width: `${pct}%` }} className={`${LANG_COLORS[lang] || 'bg-slate-500'} flex items-center justify-center transition-all duration-500`} title={`${lang}: ${pct}%`}>
                            {pct >= 10 && <span className="text-[9px] font-bold text-white font-mono px-1">{LANG_SHORT[lang] || lang.slice(0, 2)} {pct}%</span>}
                          </div>
                        );
                      })}
                    </div>
                    <div className="flex flex-wrap gap-x-3 gap-y-1 mt-2">
                      {sorted.map(([lang, count]) => {
                        const pct = Math.round((count / total) * 100);
                        return (
                          <div key={lang} className="flex items-center gap-1">
                            <span className={`w-2 h-2 rounded-full ${LANG_COLORS[lang] || 'bg-slate-500'}`} />
                            <span className="text-[10px] font-mono text-slate-400">{lang} {pct}%</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })()}
            </div>
          </div>
        )}

        {/* TAB: Enterprise Systems */}
        {activeTab === 'enterprise' && (
          <div className="p-4">
            <EnterpriseSystemsPanel />
          </div>
        )}

        {/* TAB: Documents */}
        {activeTab === 'documents' && (
          <div className="p-4">
            <ScannedDocsPanel />
          </div>
        )}

        {/* TAB: Connectors */}
        {activeTab === 'connectors' && (
          <div className="p-4">
            <ConnectorsPanel />
          </div>
        )}

        {/* TAB: Approvals */}
        {activeTab === 'approvals' && (
          <div className="p-4 space-y-4">
            <ChangeApprovalPanel requests={changeRequests} onUpdate={onChangeRequestsUpdate} />
          </div>
        )}

        {/* TAB: Governance */}
        {activeTab === 'governance' && (
          <div className="p-4">
            <GovernancePanel />
          </div>
        )}

        {/* TAB: Cloud Logs */}
        {activeTab === 'logs' && (
          <div className="p-4">
            <CloudLoggingPanel />
          </div>
        )}

        {/* TAB: Knowledge */}
        {activeTab === 'knowledge' && (
          <div className="p-4">
            <KnowledgeCapture addenda={addenda} onUpdate={onAddendaUpdate} />
          </div>
        )}

        {/* TAB: Shift Summary */}
        {activeTab === 'shift' && (
          <div className="p-4">
            <ShiftSummaryPanel summary={shiftSummary} />
          </div>
        )}

        {/* TAB: Cost & ROI */}
        {activeTab === 'cost' && (
          <div className="p-4 space-y-4">
            <CostPanel />
            <ROIPanel kpiData={kpiData} />
          </div>
        )}

        {/* TAB: Demo Script */}
        {activeTab === 'demo' && (
          <div className="p-4">
            <DemoScriptPanel lastWsEvent={lastWsEvent} />
          </div>
        )}

      </div>
    </div>
  );
}
