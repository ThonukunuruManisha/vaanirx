import { useState, useEffect } from 'react';
import { FolderOpen, Search, ChevronDown, ChevronUp, Lock } from 'lucide-react';

const SOURCE_STYLES = {
  SharePoint:         { badge: 'bg-blue-950 text-blue-400 border-blue-800',       dot: 'bg-blue-500' },
  'Google Drive':     { badge: 'bg-emerald-950 text-emerald-400 border-emerald-800', dot: 'bg-emerald-500' },
  'VaaniRx Docs':     { badge: 'bg-violet-950 text-violet-400 border-violet-800',  dot: 'bg-violet-500' },
  'VaaniRx Docs (Uploaded)': { badge: 'bg-violet-950 text-violet-400 border-violet-800', dot: 'bg-violet-500' },
};
const DEFAULT_SRC = { badge: 'bg-slate-800 text-slate-400 border-slate-700', dot: 'bg-slate-500' };

const ROLES = ['field_operator', 'qa_lead', 'safety_officer', 'medical_rep', 'admin'];

export default function ConnectorsPanel() {
  const [status, setStatus]       = useState(null);
  const [results, setResults]     = useState([]);
  const [query, setQuery]         = useState('');
  const [source, setSource]       = useState('all');
  const [role, setRole]           = useState('field_operator');
  const [searching, setSearching] = useState(false);
  const [expanded, setExpanded]   = useState(null);
  const [searched, setSearched]   = useState(false);

  useEffect(() => {
    fetch('/api/connectors/status').then(r => r.json()).then(setStatus).catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    setSearched(true);
    try {
      const r = await fetch(
        `/api/connectors/search?q=${encodeURIComponent(query)}&source=${source}&role=${role}`
      );
      const d = await r.json();
      setResults(d.results || []);
    } catch {
      setResults([]);
    } finally {
      setSearching(false);
    }
  };

  // status is { sharepoint: {...}, google_drive: {...} } — convert to array
  const connectors = status ? Object.values(status) : [];

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <FolderOpen className="w-4 h-4 text-blue-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Permission-Aware Connectors
          </h3>
        </div>
        <div className="flex items-center gap-2">
          {connectors.map(c => {
            const s = SOURCE_STYLES[c.name] || DEFAULT_SRC;
            return (
              <div key={c.name} className="flex items-center gap-1">
                <div className={`w-1.5 h-1.5 rounded-full ${c.connected ? s.dot : 'bg-slate-600'}`} />
                <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${s.badge}`}>
                  {c.name} · {c.doc_count} docs
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Search bar */}
      <div className="space-y-2">
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSearch()}
            placeholder="Search SharePoint & Drive (e.g. SOP excursion, batch release, cold room)…"
            className="flex-1 bg-slate-950/80 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-600"
          />
          <button
            onClick={handleSearch}
            disabled={searching}
            className="px-3 py-1.5 rounded-lg bg-blue-700 hover:bg-blue-600 text-white text-xs font-mono flex items-center gap-1 transition-colors cursor-pointer disabled:opacity-50"
          >
            <Search className="w-3 h-3" />
            {searching ? '…' : 'Search'}
          </button>
        </div>

        {/* Filter row */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[9px] font-mono text-slate-500">Source:</span>
          {[
            { key: 'all',       label: 'all' },
            { key: 'vaanirx',   label: 'vaanirx docs' },
            { key: 'sharepoint', label: 'sharepoint' },
            { key: 'drive',     label: 'drive' },
          ].map(s => (
            <button
              key={s.key}
              onClick={() => setSource(s.key)}
              className={`text-[9px] font-mono px-2 py-0.5 rounded-lg border transition-colors cursor-pointer ${
                source === s.key
                  ? s.key === 'vaanirx'
                    ? 'bg-violet-900/60 border-violet-700 text-violet-300'
                    : 'bg-blue-900/60 border-blue-700 text-blue-300'
                  : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-200'
              }`}
            >
              {s.label}
            </button>
          ))}
          <span className="text-[9px] font-mono text-slate-500 ml-2">Role:</span>
          <select
            value={role}
            onChange={e => setRole(e.target.value)}
            className="text-[9px] font-mono bg-slate-800 border border-slate-700 text-slate-300 rounded px-1.5 py-0.5 cursor-pointer"
          >
            {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
          </select>
          <Lock className="w-3 h-3 text-slate-500" />
          <span className="text-[9px] text-slate-500">people only see what they may see</span>
        </div>
      </div>

      {/* Results */}
      {searched && (
        <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
          {results.length === 0 ? (
            <div className="text-center text-xs text-slate-500 py-4">No results found.</div>
          ) : (
            results.map((doc, i) => {
              const srcStyle = SOURCE_STYLES[doc.source] || DEFAULT_SRC;
              const isExp = expanded === i;
              return (
                <div key={doc.id} className="bg-slate-950/80 border border-slate-800 rounded-xl overflow-hidden">
                  <button
                    onClick={() => setExpanded(isExp ? null : i)}
                    className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 cursor-pointer"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className={`text-[9px] font-mono px-1 py-0.5 rounded border ${srcStyle.badge}`}>
                          {doc.source}
                        </span>
                        <span className="text-[9px] font-mono text-slate-500 px-1 py-0.5 rounded bg-slate-800">
                          {doc.type}
                        </span>
                      </div>
                      <div className="text-[11px] font-bold text-blue-300 mt-0.5 truncate">{doc.title}</div>
                    </div>
                    <div className="flex-shrink-0 ml-2">
                      {isExp ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
                    </div>
                  </button>
                  {isExp && (
                    <div className="px-3 pb-2.5 pt-1 border-t border-slate-800/60 space-y-1.5">
                      <p className="text-[10px] text-slate-300 leading-relaxed">{doc.snippet}</p>
                      {/* File meta for real uploaded docs */}
                      {(doc.pages || doc.file_size) && (
                        <div className="flex items-center gap-2">
                          {doc.pages && (
                            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-violet-950 border border-violet-800 text-violet-400">
                              {doc.pages} page{doc.pages !== 1 ? 's' : ''}
                            </span>
                          )}
                          {doc.file_size && (
                            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-400">
                              {(doc.file_size / 1024).toFixed(1)} KB
                            </span>
                          )}
                          {doc.uploaded_at && (
                            <span className="text-[9px] font-mono text-slate-600">
                              {new Date(doc.uploaded_at).toLocaleDateString()}
                            </span>
                          )}
                        </div>
                      )}
                      {doc.permissions && (
                        <div className="text-[9px] font-mono text-slate-500 flex items-center gap-1">
                          <Lock className="w-2.5 h-2.5" />
                          Visible to: {doc.permissions?.join(', ')}
                        </div>
                      )}
                      <div className="text-[9px] font-mono text-slate-600">{doc.id}</div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>VaaniRx Docs · SharePoint · Google Drive</span>
        <span className="text-violet-400">Live uploads + Enterprise connectors · permission-filtered</span>
      </div>
    </div>
  );
}
