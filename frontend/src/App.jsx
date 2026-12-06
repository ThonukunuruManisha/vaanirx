import React from 'react';
class AppErrorBoundary extends React.Component {
constructor(props) { super(props); this.state = { err: null }; }
static getDerivedStateFromError(err) { return { err }; }
render() {
if (this.state.err) {
  return (
    <div className="min-h-screen bg-slate-950 text-rose-300 p-8 font-mono text-xs space-y-3">
      <div className="text-sm font-bold text-rose-400">UI Render Error Caught</div>
      <pre className="p-4 rounded-xl bg-slate-900 border border-rose-800 whitespace-pre-wrap">{String(this.state.err?.stack || this.state.err)}</pre>
    </div>
  );
}
return this.props.children;
}
}
import { useState, useEffect, useRef, useCallback } from 'react';
import EdgeLiveSession from './components/EdgeLiveSession';
import CommandCenter from './components/CommandCenter';
import LoginPage, { UserBadge } from './components/LoginPage';
import { pcmPlayer } from './utils/audio';
import { setupOfflineSync, getQueueLength } from './utils/offlineQueue';

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem('vaanirx_theme') || 'dark');
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('vaanirx_theme', theme);
  }, [theme]);

  const [currentUser, setCurrentUser] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem('vaanirx_user') || 'null'); } catch { return null; }
  });

  const handleLogin = (user) => {
    sessionStorage.setItem('vaanirx_user', JSON.stringify(user));
    setCurrentUser(user);
  };

  const handleLogout = () => {
    sessionStorage.removeItem('vaanirx_user');
    setCurrentUser(null);
  };

  if (!currentUser) {
    return <LoginPage onLogin={handleLogin} />;
  }

  return <AppShell currentUser={currentUser} onLogout={handleLogout} theme={theme} setTheme={setTheme} />;
}

function AppShell({   currentUser, onLogout, theme, setTheme   }) {
  const [agentStatus, setAgentStatus] = useState('idle'); // 'idle' | 'listening' | 'thinking' | 'speaking'
  const [isConnected, setIsConnected] = useState(false);
  const [isShiftActive, setIsShiftActive] = useState(false);
  const [isColdRoomMode, setIsColdRoomMode] = useState(false);
  const [detectedLanguage, setDetectedLanguage] = useState('Telugu + English');
  const [firstAudioLatency, setFirstAudioLatency] = useState(null);
  
  // Real-time State
  const [transcriptList, setTranscriptList] = useState([]);
  const [citations, setCitations] = useState([]);
  const [actions, setActions] = useState([]);
  const [pendingAction, setPendingAction] = useState(null);
  const [liveInventory, setLiveInventory] = useState([]);
  const [kpiData, setKpiData] = useState({
    queriesToday: 0,
    avgFirstAudio: '— ms',
    actionsDone: 0,
    needApproval: 0
  });

  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [pendingOfflineCount, setPendingOfflineCount] = useState(getQueueLength());
  const [addenda, setAddenda] = useState([]);
  const [changeRequests, setChangeRequests] = useState([]);
  const [languageCounts, setLanguageCounts] = useState({});
  const [shiftSummary, setShiftSummary] = useState(null);
  const [lastWsEvent, setLastWsEvent] = useState(null);

  const wsRef = useRef(null);
  const isShiftActiveRef = useRef(false);
  const agentStatusRef = useRef('idle');
  const detectedLangRef = useRef('English');
  const connectWSRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);

  // Hydrate all data from every tab's backend endpoints
  const fetchFirestoreState = useCallback(async () => {
    const role = currentUser?.role || 'field_operator';

    // ── inventory hub panel ──────────────────────────────────────────────────
    const mapV2 = s => ({
      hub: s.hub,
      quantity: s.qty_available,
      storage_temp: `${s.batch_count} batch${s.batch_count !== 1 ? 'es' : ''}`,
      qty_on_hold: s.qty_on_hold ?? 0,
      location_id: s.location_id,
      city_code: s.city_code,
    });
    const mapLegacy = s => ({
      hub: s.hub,
      quantity: s.quantity ?? 0,
      storage_temp: s.storage_temp ?? '',
      qty_on_hold: s.qty_on_hold ?? 0,
      location_id: s.id ?? '',
      city_code: '',
    });

    // Each fetch is independent — a failure in one must not block the others
    const safe = fn => fn().catch(err => { console.warn('[fetch error]', err); return null; });

    const [invRes, auditRes, kpisRes] = await Promise.all([
      safe(() => fetch(`/api/v2/inventory-summary?actor_role=${role}`)),
      safe(() => fetch('/api/audit-logs')),
      safe(() => fetch('/api/kpis')),
    ]);

    // ── Regional Cold Storage Hubs ───────────────────────────────────────────
    if (invRes?.ok) {
      try {
        const summary = await invRes.json();
        console.log('[Inventory] /api/v2/inventory-summary returned', summary?.length ?? 0, 'hubs:', summary);
        if (Array.isArray(summary) && summary.length > 0) {
          setLiveInventory(summary.map(mapV2));
        } else {
          console.warn('[Inventory] v2 empty — falling back to /api/inventory');
          const fb = await safe(() => fetch('/api/inventory'));
          if (fb?.ok) {
            const legacy = await fb.json();
            setLiveInventory(Array.isArray(legacy) ? legacy.map(mapLegacy) : []);
          }
        }
      } catch (e) {
        console.warn('[Inventory] parse error:', e);
      }
    } else {
      console.warn('[Inventory] /api/v2/inventory-summary failed — falling back to /api/inventory');
      const fb = await safe(() => fetch('/api/inventory'));
      if (fb?.ok) {
        const legacy = await fb.json();
        setLiveInventory(Array.isArray(legacy) ? legacy.map(mapLegacy) : []);
      }
    }

    // ── Audit event feed ─────────────────────────────────────────────────────
    if (auditRes?.ok) {
      try {
        const logs = await auditRes.json();
        setActions(logs.map(l => ({
          action: l.action,
          batch_id: l.batch_id,
          audit_entry: l.audit_id,
          timestamp: l.timestamp,
          details: l.details,
        })));
      } catch (e) { console.warn('[Audit] parse error:', e); }
    }

    // ── KPIs ─────────────────────────────────────────────────────────────────
    if (kpisRes?.ok) {
      try {
        const kpis = await kpisRes.json();
        setKpiData(prev => ({
          ...prev,
          queriesToday: kpis.queriesToday ?? prev.queriesToday,
          avgFirstAudio: kpis.avgFirstAudio ?? prev.avgFirstAudio,
          actionsDone: kpis.actionsDone ?? prev.actionsDone,
        }));
      } catch (e) { console.warn('[KPI] parse error:', e); }
    }
  }, [currentUser]);

  useEffect(() => {
    // fetchFirestoreState is async — all setState calls inside it are behind await,
    // so they are genuinely asynchronous and cannot cause cascading renders.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchFirestoreState();
  }, [fetchFirestoreState]);

  // Connect WebSocket to FastAPI backend
  const connectWebSocket = useCallback(() => {
    const isLocal = window.location.hostname === 'localhost' || window.location.hostname.match(/^192\.168\.|^10\.|^172\.(1[6-9]|2\d|3[01])\./);
    const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsPort = isLocal ? ':8000' : '';
    const wsUrl = `${wsProto}//${window.location.hostname}${wsPort}/ws`;

    console.log('[App] Connecting WebSocket:', wsUrl);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('[App] WebSocket Connected');
      setIsConnected(true);
      // Send SESSION_INIT immediately — carries saved resumption handle (if any)
      // so the backend can resume the Gemini Live session for this operator.
      const savedHandle = localStorage.getItem('vaanirx_session_handle') || null;
      ws.send(JSON.stringify({
        type: 'SESSION_INIT',
        session_handle: savedHandle,
        operator_id: currentUser?.user_id || 'field_operator',
        operator_role: currentUser?.role || 'field_operator',
        operator_name: currentUser?.full_name || '',
      }));
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        const { type, payload } = msg;

        setLastWsEvent(type);
        switch (type) {
          case 'SESSION_READY':
            console.log('[App] Gemini Live Session Ready:', payload);
            if (payload?.resumed) {
              console.log('[App] Session resumed from previous handle.');
            }
            break;

          case 'SESSION_HANDLE_UPDATE':
            // Save the latest Gemini session handle so next reconnect can resume
            if (payload?.handle) {
              localStorage.setItem('vaanirx_session_handle', payload.handle);
              console.log('[App] Session handle saved for resumption.');
            }
            break;

          case 'SAFETY_BLOCKED':
            console.warn('[App] Message blocked by Model Armor:', payload?.reason);
            setTranscriptList(prev => [
              ...prev,
              {
                role: 'system',
                text: `[Safety filter blocked this message: ${payload?.reason}]`,
                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
              }
            ]);
            setAgentStatus(isShiftActiveRef.current ? 'listening' : 'idle');
            break;

          case 'AUDIO_CHUNK':
            setAgentStatus('speaking');
            if (payload && payload.data) {
              pcmPlayer.playChunk(payload.data);
            }
            break;

          case 'CLEAR_AUDIO':
            console.log('[App] Received CLEAR_AUDIO: stopping local playback');
            pcmPlayer.clearAudio();
            setAgentStatus('listening');
            break;

          case 'LATENCY_METRIC':
            if (payload && payload.latency_ms) {
              setFirstAudioLatency(payload.latency_ms);
              setKpiData(prev => ({
                ...prev,
                avgFirstAudio: `${payload.latency_ms} ms`
              }));
            }
            break;

          case 'LANGUAGE_DETECTED':
            if (payload && payload.language) {
              setDetectedLanguage(payload.language);
              detectedLangRef.current = payload.language;
              setLanguageCounts(prev => ({
                ...prev,
                [payload.language]: (prev[payload.language] || 0) + 1
              }));
            }
            break;

          case 'USER_TRANSCRIPT':
            setTranscriptList(prev => [
              ...prev,
              {
                role: 'user',
                text: payload.text,
                language: payload.language,
                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
              }
            ]);
            setAgentStatus('thinking');
            break;

          case 'AGENT_TRANSCRIPT':
            setTranscriptList(prev => {
              const last = prev[prev.length - 1];
              if (last && last.role === 'model') {
                return [
                  ...prev.slice(0, -1),
                  { ...last, text: payload.text }
                ];
              }
              return [
                ...prev,
                {
                  role: 'model',
                  text: payload.text,
                  time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                }
              ];
            });
            break;

          case 'AGENT_TEXT_CHUNK':
            setTranscriptList(prev => {
              const last = prev[prev.length - 1];
              if (last && last.role === 'model') {
                return [
                  ...prev.slice(0, -1),
                  { ...last, text: last.text + payload.text }
                ];
              }
              return [
                ...prev,
                {
                  role: 'model',
                  text: payload.text,
                  time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                }
              ];
            });
            break;

          case 'CITATION_FOUND':
            if (payload && payload.citations) {
              setCitations(payload.citations);
            }
            break;

          case 'EXCURSION_CALCULATED':
            setActions(prev => [
              {
                action: 'CALC_EXCURSION',
                batch_id: payload.batch_id,
                details: `${payload.temp_c}°C for ${payload.minutes}m (${payload.status})`,
                timestamp: payload.timestamp,
                language: detectedLangRef.current
              },
              ...prev
            ]);
            break;

          case 'STOCK_DATA':
            setActions(prev => [
              {
                action: 'STOCK_CHECK',
                batch_id: 'REGIONAL',
                details: payload.summary,
                timestamp: payload.timestamp,
                language: detectedLangRef.current
              },
              ...prev
            ]);
            fetchFirestoreState();
            break;

          case 'ACTION_EXECUTED':
            setPendingAction(payload);
            setActions(prev => [
              {
                action: 'BATCH_HOLD_AND_DEVIATION',
                batch_id: payload.batch_id,
                audit_entry: payload.audit_entry || 'Audit #A9F3',
                timestamp: payload.timestamp,
                details: `Deviation ${payload.deviation_id} opened. Alert sent to Priya.`,
                language: detectedLangRef.current
              },
              ...prev
            ]);
            fetchFirestoreState();
            break;

          case 'AE_LOGGED':
            setActions(prev => [
              {
                action: 'AE_CASE_DRAFTED',
                batch_id: payload.product,
                details: `Symptom: ${payload.symptom}`,
                timestamp: payload.created_at,
                audit_entry: payload.case_id,
                language: payload.detected_language || detectedLangRef.current
              },
              ...prev
            ]);
            break;

          case 'KNOWLEDGE_CAPTURED':
            setAddenda(prev => [payload, ...prev]);
            setActions(prev => [
              {
                action: 'SOP_ADDENDUM_DRAFTED',
                batch_id: payload.addendum_id,
                details: `"${(payload.spoken_fix || '').slice(0, 60)}..."`,
                timestamp: payload.created_at,
                audit_entry: payload.addendum_id,
                language: payload.detected_language || detectedLangRef.current
              },
              ...prev
            ]);
            break;

          case 'MR_VISIT_LOGGED':
            setActions(prev => [
              {
                action: 'MR_VISIT_CRM',
                batch_id: payload.visit_id,
                details: payload.summary,
                timestamp: payload.created_at,
                audit_entry: payload.visit_id,
                language: payload.language || detectedLangRef.current
              },
              ...prev
            ]);
            break;

          case 'CHANGE_REQUESTED':
            setChangeRequests(prev => [payload, ...prev]);
            setKpiData(prev => ({
              ...prev,
              needApproval: (prev.needApproval || 0) + (payload.status === 'PENDING_QA_APPROVAL' ? 1 : 0)
            }));
            setActions(prev => [
              {
                action: payload.status === 'APPROVED_BY_PIN' ? 'CHANGE_APPROVED_PIN' : 'CHANGE_PENDING_QA',
                batch_id: payload.request_id,
                details: `${payload.change_type}: "${(payload.description || '').slice(0, 50)}..."`,
                timestamp: payload.created_at,
                audit_entry: payload.request_id,
                language: payload.detected_language || detectedLangRef.current
              },
              ...prev
            ]);
            break;

          case 'TURN_COMPLETE':
            setAgentStatus(isShiftActiveRef.current ? 'listening' : 'idle');
            break;

          case 'SHIFT_SUMMARY':
            setShiftSummary(payload);
            break;

          default:
            break;
        }
      } catch (err) {
        console.error('[App] WebSocket parse error:', err);
      }
    };

    ws.onerror = (err) => {
      console.warn('[App] WebSocket error:', err);
    };

    ws.onclose = () => {
      console.log('[App] WebSocket closed. Reconnecting in 5s...');
      setIsConnected(false);
      // Use ref to avoid self-referencing the useCallback before declaration.
      // Only reconnect when the tab is visible to prevent reconnect storms.
      if (document.visibilityState !== 'hidden') {
        setTimeout(() => connectWSRef.current?.(), 5000);
      }
    };
  }, [fetchFirestoreState, isShiftActive]);

  useEffect(() => { isShiftActiveRef.current = isShiftActive; }, [isShiftActive]);
  useEffect(() => { agentStatusRef.current = agentStatus; }, [agentStatus]);

  useEffect(() => {
    // Keep ref in sync so the onclose handler always calls the latest version.
    connectWSRef.current = connectWebSocket;
    connectWebSocket();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [connectWebSocket]);

  // Gap 2: Offline queue — listen for online/offline events, flush on reconnect
  useEffect(() => {
    const teardown = setupOfflineSync(
      (online) => setIsOnline(online),
      (count) => {
        setPendingOfflineCount(0);
        console.log(`[OfflineSync] ${count} action(s) synced to server.`);
      }
    );
    return teardown;
  }, []);

  // Gap 3: Fetch SOP addenda on mount
  const fetchAddenda = useCallback(async () => {
    try {
      const res = await fetch('/api/sop-addenda');
      if (res.ok) setAddenda(await res.json());
    } catch {
      // Non-critical — addenda panel stays empty
    }
  }, []);

  const fetchChangeRequests = useCallback(async () => {
    try {
      const res = await fetch('/api/change-requests');
      if (res.ok) setChangeRequests(await res.json());
    } catch {
      // Non-critical
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchAddenda();
  }, [fetchAddenda]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchChangeRequests();
  }, [fetchChangeRequests]);

  // Start microphone stream — AudioWorklet replaces deprecated ScriptProcessor
  const startMicStreaming = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      mediaStreamRef.current = stream;

      const w = /** @type {any} */ (window);
      const AudioContext = w.AudioContext || w.webkitAudioContext;
      const audioCtx = new AudioContext({ sampleRate: 16000 });
      audioContextRef.current = audioCtx;

      // Load the worklet module from /public so it runs off the main thread
      await audioCtx.audioWorklet.addModule('/pcm-processor.js');

      const source = audioCtx.createMediaStreamSource(stream);

      // Highpass filter: removes low-frequency industrial noise (HVAC hum, 120Hz
      // compressor oscillator) while keeping speech harmonics intact.
      // Human voice fundamentals start at ~85Hz but intelligibility lives above 300Hz.
      const hpFilter = audioCtx.createBiquadFilter();
      hpFilter.type = 'highpass';
      hpFilter.frequency.value = 300;
      hpFilter.Q.value = 0.7;

      // Dynamics compressor: boosts quiet speech relative to remaining noise floor.
      const lpFilter = audioCtx.createBiquadFilter();
      lpFilter.type = 'lowpass';
      lpFilter.frequency.value = 3400;
      lpFilter.Q.value = 0.7;
      const muteGain = audioCtx.createGain();
      muteGain.gain.value = 0;

      const workletNode = new AudioWorkletNode(audioCtx, 'pcm-processor');
      processorRef.current = workletNode;
      workletNode.port.postMessage({ type: 'SET_COLD_ROOM_MODE', enabled: isColdRoomMode });

      workletNode.port.onmessage = (e) => {
        if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
        const msg = e.data;

        if (msg.type === 'VAD_START') {
          if (agentStatusRef.current === 'speaking' && (msg.energy || 0) < 0.025) return;
          pcmPlayer.clearAudio();
          setAgentStatus('listening');
          wsRef.current.send(JSON.stringify({ type: 'AUDIO_STREAM_START' }));
          return;
        }

        if (msg.type === 'VAD_END') {
          // User stopped speaking — close the activity window so Gemini responds
          setAgentStatus('thinking');
          wsRef.current.send(JSON.stringify({ type: 'AUDIO_STREAM_END' }));
          return;
        }

        if (msg.type === 'PCM_CHUNK') {
          // Raw 16-bit PCM audio chunk — base64-encode and stream to backend
          const uint8Array = new Uint8Array(msg.buffer);
          let binary = '';
          for (let i = 0; i < uint8Array.byteLength; i++) {
            binary += String.fromCharCode(uint8Array[i]);
          }
          wsRef.current.send(JSON.stringify({
            type: 'USER_AUDIO',
            data: window.btoa(binary),
          }));
        }
      };

      source.connect(hpFilter);
      hpFilter.connect(lpFilter);
      lpFilter.connect(workletNode);
      workletNode.connect(muteGain);
      muteGain.connect(audioCtx.destination);
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'AUDIO_STREAM_START' }));
      }
      console.log('[App] AudioWorklet PCM streaming active at 16kHz (immediate capture ready)');
    } catch (err) {
      console.warn('[App] Microphone capture error:', err);
    }
  };

  const stopMicStreaming = () => {
    if (processorRef.current) {
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close();
      audioContextRef.current = null;
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach(t => t.stop());
      mediaStreamRef.current = null;
    }
    console.log('[App] Edge Microphone stopped');
  };

  const handleToggleColdRoomMode = (enabled) => {
    setIsColdRoomMode(enabled);
    if (processorRef.current) {
      processorRef.current.port.postMessage({ type: 'SET_COLD_ROOM_MODE', enabled });
    }
  };

  const handleToggleShift = () => {
    if (isShiftActive) {
      setIsShiftActive(false);
      setAgentStatus('idle');
      stopMicStreaming();
    } else {
      setIsShiftActive(true);
      setAgentStatus('listening');
      startMicStreaming();
      fetchFirestoreState();
    }
  };

  const seenShiftNotifsRef = useRef(new Set());
  useEffect(() => {
    if (!isShiftActive) { seenShiftNotifsRef.current.clear(); return; }
    let cancelled = false;
    const pollShiftNotifications = async () => {
      try {
        const actorRole = currentUser?.role || "field_operator";
        const actorId = currentUser?.user_id || currentUser?.id || "";
        const res = await fetch(`/api/v2/notifications?actor_role=${encodeURIComponent(actorRole)}&actor_id=${encodeURIComponent(actorId)}&unread_only=true`);
        if (!res.ok || cancelled) return;
        const data = await res.json();
        const items = Array.isArray(data) ? data : data.notifications || [];
        if (seenShiftNotifsRef.current.size === 0) {
          items.forEach((n) => (n.notif_id || n.id) && seenShiftNotifsRef.current.add(n.notif_id || n.id));
          if (items.length === 0) seenShiftNotifsRef.current.add("__seeded__");
          return;
        }
        for (const n of items) {
          const nid = n.notif_id || n.id;
          if (nid && !seenShiftNotifsRef.current.has(nid)) {
            seenShiftNotifsRef.current.add(nid);
            const combined = `${n.title || ""} ${n.message || ""}`;
            if (wsRef.current?.readyState === WebSocket.OPEN) {
              wsRef.current.send(JSON.stringify({
                type: "USER_TEXT",
                text: `[NOTIFICATION_UPDATE] ${n.title}: ${n.message}. Briefly announce this QA decision to the operator now.`
              }));
            }
          }
        }
      } catch (_) {}
    };
    pollShiftNotifications();
    const timer = setInterval(pollShiftNotifications, 5000);
    return () => { cancelled = true; clearInterval(timer); };
  }, [isShiftActive]);

  const handleSendText = (text) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket not ready');
      return;
    }
    // Mid-turn barge-in interruption if agent is currently speaking
    if (agentStatus === 'speaking') {
      pcmPlayer.clearAudio();
    }
    setAgentStatus('thinking');
    wsRef.current.send(JSON.stringify({
      type: 'USER_TEXT',
      text: text
    }));
  };

  const maskPinText = (txt) => {
    const t = (txt || '').trim();
    if (/^\d{4,8}$/.test(t)) return '••••';
    return t.replace(/(pin\s*(?:is|:)?\s*)(\d{4,8})/gi, '$1••••');
  };

  const handleSendChatOrPin = (rawText, isPinMode = false) => {
    const clean = (rawText || '').trim();
    if (!clean) return;
    const looksLikePin = isPinMode || /^\d{4,8}$/.test(clean);
    const displayMsg = looksLikePin ? `User PIN: ${'•'.repeat(clean.length)}` : maskPinText(clean);
    const wireMsg = looksLikePin ? `My personal User PIN is ${clean}` : clean;
    const lang = detectedLanguage || 'English';
    setTranscriptList(prev => [
      ...prev,
      { role: 'user', text: displayMsg, language: lang }
    ]);
    if (currentUser?.user_id) {
      fetch('/api/chat-history', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: currentUser.user_id, role: 'user', text: displayMsg, language: lang })
      }).catch(() => {});
    }
    handleSendText(wireMsg);
  };

  const handleInterrupt = () => {
    pcmPlayer.clearAudio();
    setAgentStatus('listening');
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'INTERRUPT' }));
    }
  };

  const handleUndoAction = async () => {
    try {
      const res = await fetch('/api/undo-action', { method: 'POST' });
      if (res.ok) {
        setPendingAction(null);
        fetchFirestoreState();
        setActions(prev => [
          {
            action: 'REVOKE_BATCH_HOLD',
            batch_id: 'B-2291',
            audit_entry: 'Audit #REVOKE',
            timestamp: new Date().toISOString(),
            details: 'Revoked within 60s emergency window.'
          },
          ...prev
        ]);
      }
    } catch (e) {
      console.error('Undo action error:', e);
    }
  };

  const handleResetDemo = async () => {
    try {
      const res = await fetch('/api/reset', { method: 'POST' });
      if (res.ok) {
        setPendingAction(null);
        setCitations([]);
        setTranscriptList([]);
        fetchFirestoreState();
      }
    } catch (e) {
      console.error('Reset demo error:', e);
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100 antialiased" style={{minWidth: '1100px'}}>
      {/* Theme toggle + 3-line User Menu — top-right corner */}
      <div className="absolute right-4 top-3 z-50 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setTheme(t => t === 'dark' ? 'light' : 'dark')}
          title={theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          className="h-8 px-2.5 rounded-lg border border-slate-700 bg-slate-900/90 hover:border-cyan-500/70 text-[11px] font-mono text-slate-200 flex items-center gap-1.5 shadow-md transition"
        >
          <span>{theme === 'dark' ? '☀️ Light' : '🌙 Dark'}</span>
        </button>
        <UserBadge user={currentUser} onLogout={onLogout} />
      </div>

      {/* Left Panel: Field Edge Live Session (Screens A, B, C) */}
      <div className="h-full flex-shrink-0 overflow-hidden" style={{width: '420px'}}>
        <EdgeLiveSession
          agentStatus={agentStatus}
          isConnected={isConnected}
          isShiftActive={isShiftActive}
          onToggleShift={handleToggleShift}
          isColdRoomMode={isColdRoomMode}
          onToggleColdRoomMode={handleToggleColdRoomMode}
          language={detectedLanguage}
          firstAudioLatency={firstAudioLatency}
          onSendText={handleSendText}
          onInterrupt={handleInterrupt}
          onResetDemo={handleResetDemo}
          isOnline={isOnline}
          pendingOfflineCount={pendingOfflineCount}
          currentUser={currentUser}
          liveInventory={liveInventory}
          lastAction={actions[0] || null}
        />
      </div>

      {/* Right Panel: QA Command Center (Screen D) */}
      <div className="h-full flex-grow min-w-0 overflow-hidden">
        <CommandCenter
          onSendText={handleSendChatOrPin}
          transcriptList={transcriptList}
          citations={citations}
          actions={actions}
          pendingAction={pendingAction}
          onUndoAction={handleUndoAction}
          kpiData={kpiData}
          liveInventory={liveInventory}
          addenda={addenda}
          onAddendaUpdate={fetchAddenda}
          changeRequests={changeRequests}
          onChangeRequestsUpdate={fetchChangeRequests}
          languageCounts={languageCounts}
          detectedLanguage={detectedLanguage}
          shiftSummary={shiftSummary}
          lastWsEvent={lastWsEvent}
          currentUser={currentUser}
        />
      </div>
    </div>
  );
}
