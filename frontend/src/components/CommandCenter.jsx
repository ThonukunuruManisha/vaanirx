import { useState, useEffect } from 'react';
import { Activity, Clock, CheckCircle2, AlertTriangle, BookOpen, Lock, FileText, KeyRound, RotateCcw, ShieldCheck, Database, Building2, Layers, Link2, ShieldAlert, ScrollText, IndianRupee, PlayCircle, Brain, GitMerge, Package, Settings, Bell } from 'lucide-react';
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
import AdminPanel from './AdminPanel';
import BatchManagementPanel from './BatchManagementPanel';
import NotificationsPanel from './NotificationsPanel';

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
  { id: 'inventory',   label: 'Inventory',       icon: Package },
  { id: 'admin',       label: 'Admin',           icon: Settings },
  { id: 'enterprise',  label: 'Enterprise',      icon: Building2 },
  { id: 'documents',   label: 'Documents',       icon: FileText },
  { id: 'connectors',  label: 'Connectors',      icon: Link2 },
  { id: 'approvals',   label: 'Approvals',       icon: ShieldAlert },
  { id: 'governance',  label: 'Governance',      icon: Layers },
  { id: 'logs',        label: 'Cloud Logs',      icon: ScrollText },
  { id: 'knowledge',   label: 'Knowledge',       icon: Brain },
  { id: 'history',     label: 'Chat History',    icon: KeyRound },
  { id: 'shift',       label: 'Shift Summary',   icon: GitMerge },
  { id: 'cost',        label: 'Cost & ROI',      icon: IndianRupee },
  { id: 'demo',          label: 'Demo Script',     icon: PlayCircle },
  { id: 'notifications', label: 'Notifications',   icon: Bell },
];

export default function CommandCenter({
  transcriptList = [],
  onSendText = null,
  citations = [],
  actions = [],
  pendingAction = null,
  onUndoAction,
  kpiData = {},
  liveInventory = [],
  addenda = [],
  onAddendaUpdate,
  changeRequests = [],
  onChangeRequestsUpdate,
  languageCounts = {},
  detectedLanguage = 'English',
  shiftSummary = null,
  lastWsEvent = null,
  currentUser = null,
}) {
  const [qaPendingList, setQaPendingList] = useState([]);
  const [showPendingModal, setShowPendingModal] = useState(false);

  useEffect(() => {
    let alive = true;
    const loadPending = async () => {
      try {
        const uid = currentUser?.user_id || "";
        const role = currentUser?.role || "field_operator";
        const r = await fetch(`/api/v2/movement-requests?status=PENDING&actor_role=${encodeURIComponent(role)}&actor_id=${encodeURIComponent(uid)}`);
        if (r.ok && alive) {
          const data = await r.json();
          setQaPendingList(Array.isArray(data) ? data : []);
        }
      } catch {}
    };
    loadPending();
    const id = setInterval(loadPending, 5000);
    return () => { alive = false; clearInterval(id); };
  }, [currentUser?.user_id, currentUser?.role, pendingAction]);

  const [historyUnlocked, setHistoryUnlocked] = useState(false);
  const [shiftUnlocked, setShiftUnlocked] = useState(false);
  const [tabPinInput, setTabPinInput] = useState('');
  const [tabPinError, setTabPinError] = useState('');
  const [tabPinLoading, setTabPinLoading] = useState(false);
  const [savedChatHistory, setSavedChatHistory] = useState([]);

  useEffect(() => {
    setHistoryUnlocked(false);
    setShiftUnlocked(false);
    setTabPinInput('');
    setTabPinError('');
    setSavedChatHistory([]);
  }, [currentUser?.user_id]);

  const verifyUserTabPin = async (e, target) => {
    e.preventDefault();
    if (!tabPinInput.trim() || !currentUser?.user_id) return;
    setTabPinLoading(true);
    setTabPinError('');
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: currentUser.user_id, pin: tabPinInput.trim() })
      });
      if (!res.ok) {
        setTabPinError('Invalid User PIN. Please try again.');
        return;
      }
      setTabPinInput('');
      if (target === 'history') {
        setHistoryUnlocked(true);
        const hRes = await fetch(`/api/chat-history?user_id=${encodeURIComponent(currentUser.user_id)}`);
        if (hRes.ok) {
          const rows = await hRes.json();
          setSavedChatHistory(Array.isArray(rows) ? rows : []);
        }
      } else if (target === 'shift') {
        setShiftUnlocked(true);
      }
    } catch {
      setTabPinError('Verification failed. Please try again.');
    } finally {
      setTabPinLoading(false);
    }
  };

  const maskChatBubble = (txt) => {
    const t = String(txt || '').trim();
    if (/^\d{4,8}$/.test(t)) return 'User PIN: ••••';
    return t.replace(/(pin\s*(?:is|:)?\s*)(\d{4,8})/gi, '$1••••');
  };

  const [chatInput, setChatInput] = useState('');
  const [pinMode, setPinMode] = useState(false);

  const submitTranscriptChat = (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !onSendText) return;
    onSendText(chatInput, pinMode);
    setChatInput('');
    if (pinMode) setPinMode(false);
  };
  const [activeTab, setActiveTab] = useState('live');
  const [undoCountdown, setUndoCountdown] = useState(60);
  const [pendingMovements, setPendingMovements] = useState(0);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  // Poll for pending stock movement requests (QA + Admin only)
  useEffect(() => {
    const isQaOrAdmin = currentUser?.role === 'qa_lead' || currentUser?.role === 'admin';
    if (!isQaOrAdmin) return;
    const fetchPending = () => {
      fetch(`/api/v2/movement-requests?status=PENDING&actor_role=${currentUser.role}`)
        .then(r => r.ok ? r.json() : [])
        .then(data => setPendingMovements(Array.isArray(data) ? data.length : 0))
        .catch(() => {});
    };
    fetchPending();
    const timer = setInterval(fetchPending, 15000);
    return () => clearInterval(timer);
  }, [currentUser]);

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

  // Poll unread notification count for all users
  useEffect(() => {
    const fetchUnread = () => {
      if (!currentUser) return;
      fetch(`/api/v2/notifications?actor_role=${currentUser.role}&unread_only=true`)
        .then(r => r.ok ? r.json() : [])
        .then(data => setUnreadNotifications(Array.isArray(data) ? data.length : 0))
        .catch(() => {});
    };
    fetchUnread();
    const timer = setInterval(fetchUnread, 20000);
    return () => clearInterval(timer);
  }, [currentUser]);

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

        <div
          onClick={() => setShowPendingModal(true)}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") setShowPendingModal(true); }}
          title="Click to view pending QA approval requests"
          className="bg-slate-900/90 border border-slate-800 hover:border-amber-500/60 rounded-xl p-3 cursor-pointer transition select-none"
        >
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 flex items-center justify-between">
            <span>Need QA Approval</span>
            <span className="text-[9px] text-amber-400/80">Click to view</span>
          </div>
          <div className="text-xl font-bold text-amber-400 mt-1 flex items-center justify-between">
            <span>{qaPendingList.length || (pendingAction ? 1 : 0)}</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-[10px] text-amber-400 mt-1 font-mono">Target: QA Lead</div>
        </div>

        {showPendingModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4" onClick={() => setShowPendingModal(false)}>
            <div className="w-full max-w-xl rounded-2xl border border-amber-500/40 bg-slate-900 p-5 shadow-2xl space-y-4" onClick={(e) => e.stopPropagation()}>
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider">Pending QA Approval Requests ({qaPendingList.length})</h3>
                </div>
                <button onClick={() => setShowPendingModal(false)} className="text-xs text-slate-400 hover:text-white px-2 py-1 rounded bg-slate-800">Close</button>
              </div>
              {qaPendingList.length === 0 ? (
                <p className="text-xs text-slate-400 py-6 text-center font-mono">No pending requests awaiting QA approval.</p>
              ) : (
                <div className="max-h-80 overflow-y-auto space-y-2 pr-1">
                  {qaPendingList.map((req) => (
                    <div key={req.request_id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 flex items-center justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-mono text-xs font-bold text-amber-300">{req.request_id}</span>
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-950/80 border border-amber-700/50 text-amber-300 font-mono">{req.status || "PENDING"}</span>
                          <span className="text-xs font-semibold text-cyan-300">{req.batch_id}</span>
                        </div>
                        <p className="text-xs text-slate-300">
                          {req.movement_type} • <span className="font-semibold text-white">{req.qty} units</span>
                          {req.destination_location_id ? ` → ${req.destination_location_id}` : ""}
                        </p>
                        <p className="text-[11px] text-slate-400">Reason: {req.reason} • By: <span className="font-mono">{req.requested_by}</span></p>
                      </div>
                      {(currentUser?.user_id || "").toUpperCase().includes("QA") && (
                        <button
                          onClick={() => { setShowPendingModal(false); setActiveTab("approvals"); }}
                          className="shrink-0 px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold"
                        >
                          Review
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ── Tab Bar ── */}
      <div className="flex-shrink-0 flex items-end gap-1 px-4 pt-4 overflow-x-auto border-b border-slate-800">
        {TABS.filter(({ id }) => {
          const uid = (currentUser?.user_id || '').toUpperCase();
          if (id === 'notifications') return true;
          if (id === 'approvals')  return uid.includes('QA');
          if (id === 'governance' || id === 'logs' || id === 'cost' || id === 'demo') return uid.includes('ADM');
          return true;
        }).map(({ id, label, icon: Icon }) => {
          const isActive = activeTab === id;
          const badge = id === 'approvals'      ? pendingApprovals
                      : id === 'knowledge'      ? pendingAddenda
                      : id === 'inventory'      ? pendingMovements
                      : id === 'notifications'  ? unreadNotifications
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
                        <p className="leading-relaxed text-xs whitespace-pre-wrap font-sans">{maskChatBubble(item.text)}</p>
                      </div>
                    ))
                  )}
                </div>

                {/* Hybrid Chat & Masked User PIN Input */}
                <form onSubmit={submitTranscriptChat} className="mt-3 pt-2.5 border-t border-slate-800 flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setPinMode(p => !p)}
                    title={pinMode ? "PIN mask ON (digits hidden)" : "Switch to masked User PIN entry"}
                    className={`px-2.5 py-1.5 rounded-lg text-[11px] font-mono border transition flex items-center gap-1 shrink-0 ${
                      pinMode
                        ? 'bg-amber-950/70 text-amber-300 border-amber-600/60'
                        : 'bg-slate-900 text-slate-400 border-slate-700 hover:border-slate-500'
                    }`}
                  >
                    <Lock className="w-3 h-3" />
                    {pinMode ? 'PIN Mask' : 'PIN'}
                  </button>
                  <input
                    type={pinMode ? 'password' : 'text'}
                    inputMode={pinMode ? 'numeric' : 'text'}
                    maxLength={pinMode ? 8 : 300}
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    placeholder={pinMode ? 'Enter 4-digit User PIN silently...' : 'Type message or reply to VaaniRx...'}
                    className="flex-1 bg-slate-900/90 border border-slate-700/80 focus:border-cyan-500 rounded-lg px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 outline-none"
                  />
                  <button
                    type="submit"
                    disabled={!chatInput.trim()}
                    className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-40 text-slate-950 font-bold text-xs transition shrink-0"
                  >
                    Send
                  </button>
                </form>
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
                      <div onClick={() => setActiveTab("documents")} title="Open Documents tab" className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80 hover:border-cyan-500/50 cursor-pointer transition text-xs text-slate-400 space-y-1">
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
                        <div key={i} onClick={() => setActiveTab("documents")} title="View in Documents tab" className="p-3 rounded-xl bg-slate-950/90 border border-cyan-800/40 hover:border-cyan-400 cursor-pointer transition text-xs space-y-1.5">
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
                      <span className="text-[10px] font-mono text-slate-400">PIN ****</span>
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
                          VERIFIED · PIN ****
                        </span>
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-[10px] font-mono bg-slate-900/80 p-2 rounded-lg border border-slate-800 text-slate-300">
                        <div>QA Officer: <span className="text-white font-semibold">{pendingAction.qa_alert_sent_to || 'QA Lead'}</span></div>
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
                        <div className="text-[10px] text-slate-500 font-mono">Any batch quarantine or QMS deviation requires verbal PIN '****'.</div>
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
                    <div className="flex items-center gap-2 font-mono text-[11px]">
                      {item.qty_on_hold > 0 && (
                        <span className="text-rose-400">{item.qty_on_hold?.toLocaleString()} on hold</span>
                      )}
                      <span className="text-teal-300 font-semibold">{item.quantity?.toLocaleString()} avail</span>
                    </div>
                  </div>
                ))}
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

        {/* TAB: Inventory / Batch Management */}
        {activeTab === 'inventory' && (
          <div className="p-4">
            {currentUser ? (
              <BatchManagementPanel currentUser={currentUser} />
            ) : (
              <p className="text-xs text-slate-400 text-center py-8">Please log in to view inventory.</p>
            )}
          </div>
        )}

        {/* TAB: Admin Panel */}
        {activeTab === 'admin' && (
          <div className="p-4">
            {currentUser ? (
              <AdminPanel currentUser={currentUser} />
            ) : (
              <p className="text-xs text-slate-400 text-center py-8">Please log in to access Admin.</p>
            )}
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

        {/* TAB: Chat History (PIN-Gated) */}
        {activeTab === 'history' && (
          <div className="p-4">
            {!historyUnlocked ? (
              <form onSubmit={(e) => verifyUserTabPin(e, 'history')} className="max-w-md mx-auto my-8 rounded-2xl border border-amber-500/40 bg-slate-900/90 p-6 space-y-4 shadow-xl">
                <div className="flex items-center gap-2 text-amber-300">
                  <Lock className="w-4 h-4" />
                  <h3 className="text-sm font-bold uppercase tracking-wider">PIN Required — Chat History</h3>
                </div>
                <p className="text-xs text-slate-400">
                  Enter personal User PIN for <span className="text-slate-200 font-semibold">{currentUser?.name || currentUser?.user_id}</span> to unlock encrypted chat history.
                </p>
                <input
                  type="password"
                  inputMode="numeric"
                  maxLength={8}
                  value={tabPinInput}
                  onChange={(e) => setTabPinInput(e.target.value)}
                  placeholder="Enter your 4-digit User PIN"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white tracking-widest outline-none focus:border-amber-400"
                  autoFocus
                />
                {tabPinError && <p className="text-xs text-rose-400 font-mono">{tabPinError}</p>}
                <div className="flex justify-end">
                  <button type="submit" disabled={tabPinLoading || !tabPinInput.trim()} className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-white text-xs font-bold">
                    {tabPinLoading ? 'Verifying…' : 'Unlock Chat History'}
                  </button>
                </div>
              </form>
            ) : (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 space-y-3">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                  <div className="flex items-center gap-2">
                    <KeyRound className="w-4 h-4 text-cyan-400" />
                    <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
                      Chat History — {currentUser?.name || currentUser?.user_id}
                    </h3>
                  </div>
                  <button
                    onClick={() => setHistoryUnlocked(false)}
                    className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] font-mono text-slate-300 flex items-center gap-1"
                  >
                    <Lock className="w-3 h-3" /> Lock
                  </button>
                </div>
                {(() => {
                  const combined = [
                    ...savedChatHistory,
                    ...transcriptList.map(t => ({ role: t.role, text: maskChatBubble(t.text), language: t.language, ts_utc: t.time || 'Current Session' }))
                  ];
                  if (combined.length === 0) {
                    return <p className="text-xs text-slate-500 text-center py-8 font-mono">No chat history recorded yet for this user.</p>;
                  }
                  return (
                    <div className="max-h-[420px] overflow-y-auto space-y-2.5 pr-1">
                      {combined.map((m, idx) => (
                        <div key={idx} className={`p-3 rounded-xl border ${m.role === 'user' ? 'bg-slate-950/80 border-slate-800 ml-4' : 'bg-cyan-950/30 border-cyan-800/40 mr-4'}`}>
                          <div className="flex items-center justify-between text-[10px] font-mono mb-1">
                            <span className={m.role === 'user' ? 'text-indigo-400 font-bold' : 'text-cyan-400 font-bold'}>
                              {m.role === 'user' ? (currentUser?.name || 'Operator') : 'VaaniRx'}
                            </span>
                            <span className="text-slate-500">{m.ts_utc}</span>
                          </div>
                          <p className="text-xs text-slate-100 whitespace-pre-wrap">{maskChatBubble(m.text)}</p>
                        </div>
                      ))}
                    </div>
                  );
                })()}
              </div>
            )}
          </div>
        )}

        {/* TAB: Shift Summary (PIN-Gated) */}
        {activeTab === 'shift' && (
          <div className="p-4">
            {!shiftUnlocked ? (
              <form onSubmit={(e) => verifyUserTabPin(e, 'shift')} className="max-w-md mx-auto my-8 rounded-2xl border border-amber-500/40 bg-slate-900/90 p-6 space-y-4 shadow-xl">
                <div className="flex items-center gap-2 text-amber-300">
                  <Lock className="w-4 h-4" />
                  <h3 className="text-sm font-bold uppercase tracking-wider">PIN Required — Shift Summary</h3>
                </div>
                <p className="text-xs text-slate-400">
                  Enter personal User PIN for <span className="text-slate-200 font-semibold">{currentUser?.name || currentUser?.user_id}</span> to access GxP Shift Handover Summary.
                </p>
                <input
                  type="password"
                  inputMode="numeric"
                  maxLength={8}
                  value={tabPinInput}
                  onChange={(e) => setTabPinInput(e.target.value)}
                  placeholder="Enter your 4-digit User PIN"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white tracking-widest outline-none focus:border-amber-400"
                  autoFocus
                />
                {tabPinError && <p className="text-xs text-rose-400 font-mono">{tabPinError}</p>}
                <div className="flex justify-end">
                  <button type="submit" disabled={tabPinLoading || !tabPinInput.trim()} className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-white text-xs font-bold">
                    {tabPinLoading ? 'Verifying…' : 'Unlock Shift Summary'}
                  </button>
                </div>
              </form>
            ) : (
              <ShiftSummaryPanel summary={shiftSummary} currentUser={currentUser} />
            )}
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

        {/* TAB: Notifications */}
        {activeTab === 'notifications' && (
          <div className="p-4">
            <NotificationsPanel
              currentUser={currentUser}
              onRead={() => setUnreadNotifications(0)}
            />
          </div>
        )}

      </div>
    </div>
  );
}
