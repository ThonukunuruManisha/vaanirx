import { useState, useEffect, useRef } from 'react';
import { ScanLine, FileText, Search, Upload, CheckCircle2, AlertCircle, ChevronDown, ChevronUp } from 'lucide-react';

const TYPE_COLORS = {
  'Certificate of Analysis':          'bg-emerald-950 text-emerald-400 border-emerald-800',
  'Deviation Form (Scanned)':         'bg-rose-950 text-rose-400 border-rose-800',
  'Temperature Log (Scanned)':        'bg-blue-950 text-blue-400 border-blue-800',
  'Batch Manufacturing Record (Scanned)': 'bg-indigo-950 text-indigo-400 border-indigo-800',
  'Prescription (Scanned)':           'bg-amber-950 text-amber-400 border-amber-800',
};
const DEFAULT_BADGE = 'bg-slate-800 text-slate-400 border-slate-700';

export default function ScannedDocsPanel() {
  const [docs, setDocs] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const fileInputRef = useRef(null);

  // Load scanned docs index on mount
  useEffect(() => {
    fetch('/api/scanned-docs')
      .then(r => r.json())
      .then(d => setDocs(d.documents || []))
      .catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearching(true);
    setSearchResults(null);
    try {
      const r = await fetch(`/api/scanned-docs/search?q=${encodeURIComponent(searchQuery)}`);
      const d = await r.json();
      setSearchResults(d.results || []);
    } catch {
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadResult(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const r = await fetch(
        `/api/scanned-docs/upload?doc_id=${encodeURIComponent(file.name)}&title=${encodeURIComponent(file.name)}`,
        { method: 'POST', body: form }
      );
      const d = await r.json();
      setUploadResult(d);
      // Refresh index
      fetch('/api/scanned-docs').then(r => r.json()).then(d => setDocs(d.documents || []));
    } catch (err) {
      setUploadResult({ error: String(err) });
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const displayDocs = searchResults !== null ? searchResults : docs;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <ScanLine className="w-4 h-4 text-violet-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Document AI — Scanned Records
          </h3>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-violet-950 text-violet-400 border border-violet-800">
            {docs.length} indexed
          </span>
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-1 px-2 py-1 rounded-lg bg-violet-900/60 hover:bg-violet-800 border border-violet-700/50 text-violet-300 text-[10px] font-mono transition-colors cursor-pointer disabled:opacity-50"
          >
            <Upload className="w-3 h-3" />
            {uploading ? 'Processing…' : 'Upload PDF'}
          </button>
          <input ref={fileInputRef} type="file" accept=".pdf,.png,.jpg,.jpeg,.tiff" className="hidden" onChange={handleUpload} />
        </div>
      </div>

      {/* Search Bar */}
      <div className="flex gap-2">
        <input
          type="text"
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSearch()}
          placeholder="Search scanned records (e.g. batch B-2291, temperature, COA)…"
          className="flex-1 bg-slate-950/80 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-violet-600"
        />
        <button
          onClick={handleSearch}
          disabled={searching}
          className="px-3 py-1.5 rounded-lg bg-violet-700 hover:bg-violet-600 text-white text-xs font-mono transition-colors flex items-center gap-1 cursor-pointer disabled:opacity-50"
        >
          <Search className="w-3 h-3" />
          {searching ? '…' : 'Search'}
        </button>
        {searchResults !== null && (
          <button
            onClick={() => { setSearchResults(null); setSearchQuery(''); }}
            className="px-2 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 text-xs font-mono transition-colors cursor-pointer"
          >
            Clear
          </button>
        )}
      </div>

      {/* Upload Result */}
      {uploadResult && (
        <div className={`p-3 rounded-xl border text-xs ${
          uploadResult.error
            ? 'bg-rose-950/60 border-rose-800 text-rose-300'
            : 'bg-emerald-950/60 border-emerald-800'
        }`}>
          {uploadResult.error ? (
            <div className="flex items-center gap-2 text-rose-300">
              <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
              {uploadResult.error}
            </div>
          ) : (
            <div className="flex items-center justify-between gap-4">
              {/* Left: success message */}
              <div className="flex items-center gap-2 font-bold text-emerald-300">
                <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                <span>
                  "{uploadResult.title || uploadResult.doc_id}" uploaded successfully
                </span>
              </div>
              {/* Right: file meta pills */}
              <div className="flex items-center gap-2 flex-shrink-0 text-[10px] font-mono">
                <span className="px-2 py-0.5 rounded bg-emerald-900/60 border border-emerald-700 text-emerald-300">
                  {uploadResult.pages} page{uploadResult.pages !== 1 ? 's' : ''}
                </span>
                <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-300">
                  {uploadResult.file_size ? `${(uploadResult.file_size / 1024).toFixed(1)} KB` : '—'}
                </span>
                <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-400">
                  {uploadResult.gcs_uri?.startsWith('gs://') ? 'Cloud' : 'Local'}
                </span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Search status */}
      {searchResults !== null && (
        <div className="text-[10px] font-mono text-slate-400">
          {searchResults.length} result{searchResults.length !== 1 ? 's' : ''} for "{searchQuery}"
        </div>
      )}

      {/* Document List */}
      <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
        {displayDocs.length === 0 ? (
          <div className="text-center text-xs text-slate-500 py-4">
            {searchResults !== null ? 'No matching scanned records found.' : 'No scanned records indexed.'}
          </div>
        ) : (
          displayDocs.map((doc) => {
            const isExpanded = expandedId === doc.id;
            const badgeClass = TYPE_COLORS[doc.type] || DEFAULT_BADGE;
            return (
              <div key={doc.id} className="bg-slate-950/80 border border-slate-800/80 rounded-xl overflow-hidden">
                {/* Row */}
                <button
                  onClick={() => setExpandedId(isExpanded ? null : doc.id)}
                  className="w-full flex items-center justify-between p-2.5 text-left hover:bg-slate-800/40 transition-colors cursor-pointer"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <FileText className="w-3.5 h-3.5 text-violet-400 flex-shrink-0" />
                    <div className="min-w-0">
                      <div className="text-[11px] font-bold font-mono text-cyan-300 truncate">{doc.id}</div>
                      <div className="text-[10px] text-slate-300 truncate">{doc.title}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0 ml-2">
                    <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${badgeClass}`}>
                      {doc.type?.replace(' (Scanned)', '')}
                    </span>
                    <span className="text-[9px] font-mono text-slate-500 px-1.5 py-0.5 rounded bg-slate-800">
                      {doc.source}
                    </span>
                    {isExpanded ? <ChevronUp className="w-3 h-3 text-slate-500" /> : <ChevronDown className="w-3 h-3 text-slate-500" />}
                  </div>
                </button>

                {/* Expanded snippet */}
                {isExpanded && doc.snippet && (
                  <div className="px-3 pb-3 pt-1 border-t border-slate-800/60">
                    <pre className="text-[10px] text-slate-300 font-sans whitespace-pre-wrap leading-relaxed max-h-48 overflow-y-auto">
                      {doc.snippet}
                    </pre>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>Document AI — Scanned Records</span>
        <span>Supports PDF, PNG, JPG, TIFF</span>
      </div>
    </div>
  );
}
