import { useState, useEffect } from 'react';
import { TrendingUp, Clock, Users, IndianRupee } from 'lucide-react';

// Business assumptions — match the slide
const MIN_SAVED_PER_QUERY = 8;      // minutes
const COST_PER_HOUR_INR   = 300;    // blended staff cost ₹/h
const WRITE_OFF_PER_MONTH = 10.0;   // ₹ lakh (2 rejections × ₹5 L each)
const CLOUD_COST_LAKH     = 2.0;    // ₹ lakh/month pilot cloud cost

function toL(inr) {
  return (inr / 100000).toFixed(1);
}

const PRICING = [
  { value: '₹999',       label: 'per seat / month, all languages included', sub: '(or ₹8 per resolved action)', color: 'text-amber-400' },
  { value: '~₹360',      label: 'blended cost to serve per seat',           sub: null,                           color: 'text-amber-300' },
  { value: '64% → 75%',  label: 'gross margin today → with caching',        sub: null,                           color: 'text-emerald-400' },
  { value: '< 1 month',  label: 'payback on pilot integration',             sub: null,                           color: 'text-cyan-400' },
];

export default function ROIPanel({ kpiData = {}, liveQueryCount = 0 }) {
  const [usage, setUsage] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const r = await fetch('/api/governance/usage');
        const d = await r.json();
        if (!cancelled) setUsage(d);
      } catch { /* ignore */ }
    };
    load();
    // Refresh every 30s to pick up new queries as they happen
    const t = setInterval(load, 30000);
    return () => { cancelled = true; clearInterval(t); };
  }, []);

  // Live counts — from Firestore via governance/usage
  const queriesThisMonth  = usage?.queries_this_month  ?? kpiData?.queriesThisMonth ?? liveQueryCount ?? 0;
  const queriesToday      = usage?.queries_today        ?? kpiData?.queriesToday ?? 0;
  const actionsTotal      = usage?.actions_done         ?? 0;
  const stockMovements    = usage?.stock_movements_total ?? 0;
  const openDeviations    = usage?.open_deviations      ?? 0;
  const isLive            = usage?._source === 'firestore_live';

  // Derived metrics — update automatically as queries accumulate
  const minutesSaved   = queriesThisMonth * MIN_SAVED_PER_QUERY;
  const hoursSaved     = Math.round(minutesSaved / 60);
  const timeSavedINR   = hoursSaved * COST_PER_HOUR_INR;           // in ₹
  const timeSavedLakh  = timeSavedINR / 100000;
  const totalValueLakh = timeSavedLakh + WRITE_OFF_PER_MONTH;
  const roi            = totalValueLakh > 0
    ? Math.round(totalValueLakh / CLOUD_COST_LAKH)
    : 0;

  const KPI_CARDS = [
    {
      value: queriesThisMonth > 0 ? `${(queriesThisMonth / 1000).toFixed(1)}k` : '—',
      label: 'queries / month',
      sub: `${queriesToday} today`,
      icon: Users,
      color: 'text-blue-400',
      border: 'border-blue-800/50',
      bg: 'bg-blue-950/30',
      live: true,
    },
    {
      value: '× 8 min',
      label: 'saved per query',
      sub: '~10 min → ~1.5 min',
      icon: Clock,
      color: 'text-violet-400',
      border: 'border-violet-800/50',
      bg: 'bg-violet-950/30',
      live: false,
    },
    {
      value: hoursSaved > 0 ? `= ${hoursSaved.toLocaleString()} h` : '= — h',
      label: 'staff hours back',
      sub: `× ₹${COST_PER_HOUR_INR} / h blended`,
      icon: TrendingUp,
      color: 'text-cyan-400',
      border: 'border-cyan-800/50',
      bg: 'bg-cyan-950/30',
      live: true,
    },
    {
      value: timeSavedLakh > 0 ? `₹${toL(timeSavedINR)} L` : '—',
      label: 'time value / month',
      sub: `+ ₹${WRITE_OFF_PER_MONTH} L avoided write-offs*`,
      icon: IndianRupee,
      color: 'text-emerald-400',
      border: 'border-emerald-800/50',
      bg: 'bg-emerald-950/40',
      live: true,
    },
  ];

  const maxBar = Math.max(CLOUD_COST_LAKH, timeSavedLakh || 22.5, WRITE_OFF_PER_MONTH);
  const BARS = [
    { label: 'Cloud cost',          value: `₹${CLOUD_COST_LAKH} L`, amount: CLOUD_COST_LAKH,  color: 'bg-rose-500',    text: 'text-rose-300',    live: false },
    { label: 'Time saved',          value: timeSavedLakh > 0 ? `₹${toL(timeSavedINR)} L` : '—', amount: timeSavedLakh, color: 'bg-emerald-500', text: 'text-emerald-300', live: true },
    { label: 'Write-offs avoided',  value: `₹${WRITE_OFF_PER_MONTH} L`, amount: WRITE_OFF_PER_MONTH, color: 'bg-blue-500', text: 'text-blue-300', live: false },
  ];

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <TrendingUp className="w-4 h-4 text-emerald-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Commercial Viability &amp; ROI
          </h3>
        </div>
        <div className="flex items-center gap-2">
          {roi > 0 && (
            <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
              ~{roi}× return
            </span>
          )}
          <span className={`flex items-center gap-1 text-[9px] font-mono ${isLive ? 'text-cyan-400' : 'text-slate-500'}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${isLive ? 'bg-cyan-400 animate-pulse' : 'bg-slate-600'}`} />
            {isLive ? 'firestore live' : 'static'}
          </span>
        </div>
      </div>

      {/* Live Firestore activity strip */}
      <div className="grid grid-cols-3 gap-2">
        {[
          { label: 'Total actions', value: actionsTotal, color: 'text-cyan-400',    dot: 'bg-cyan-500' },
          { label: 'Stock moves',   value: stockMovements, color: 'text-blue-400',  dot: 'bg-blue-500' },
          { label: 'Open deviations', value: openDeviations, color: 'text-rose-400', dot: 'bg-rose-500' },
        ].map(s => (
          <div key={s.label} className="bg-slate-950/80 border border-slate-800 rounded-xl p-2 text-center">
            <div className="flex items-center justify-center gap-1 mb-0.5">
              <span className={`w-1.5 h-1.5 rounded-full ${s.dot} ${isLive ? 'animate-pulse' : ''}`} />
              <span className={`text-base font-bold font-mono ${s.color}`}>{s.value}</span>
            </div>
            <div className="text-[9px] text-slate-500 font-mono">{s.label}</div>
          </div>
        ))}
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 gap-2">
        {KPI_CARDS.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className={`${k.bg} border ${k.border} rounded-xl p-2.5 space-y-0.5`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  <Icon className={`w-3 h-3 ${k.color}`} />
                  <span className={`text-base font-bold font-mono ${k.color}`}>{k.value}</span>
                </div>
                {k.live && (
                  <span className="text-[8px] font-mono text-cyan-500 bg-cyan-950/60 px-1 rounded">live</span>
                )}
              </div>
              <div className="text-[10px] text-slate-300 font-medium">{k.label}</div>
              <div className="text-[9px] text-slate-500">{k.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Bar chart */}
      <div className="space-y-2">
        <div className="text-[9px] font-mono uppercase tracking-wider text-slate-500">
          Pilot · monthly cost vs value (₹ lakh)
        </div>
        {BARS.map((b) => (
          <div key={b.label} className="flex items-center gap-2">
            <div className="w-28 text-[10px] text-slate-400 text-right flex-shrink-0 flex items-center justify-end gap-1">
              {b.live && <span className="w-1 h-1 rounded-full bg-cyan-400 animate-pulse flex-shrink-0" />}
              {b.label}
            </div>
            <div className="flex-1 bg-slate-800 rounded-full h-4 overflow-hidden">
              <div
                className={`${b.color} h-4 rounded-full transition-all duration-700`}
                style={{ width: `${Math.min((b.amount / maxBar) * 100, 100)}%` }}
              />
            </div>
            <div className={`text-[11px] font-bold font-mono ${b.text} w-16 flex-shrink-0`}>{b.value}</div>
          </div>
        ))}
      </div>

      {/* Pricing & Margin — static projections */}
      <div className="bg-slate-950/80 border border-slate-700 rounded-xl p-3 space-y-2.5">
        <div className="text-[9px] font-mono uppercase tracking-wider text-slate-500 mb-1">
          Pricing &amp; Margin
        </div>
        {PRICING.map((p) => (
          <div key={p.value}>
            <div className={`text-xl font-bold font-mono ${p.color}`}>{p.value}</div>
            <div className="text-[10px] text-slate-300">{p.label}</div>
            {p.sub && <div className="text-[9px] text-slate-500">{p.sub}</div>}
          </div>
        ))}
        <div className="text-[8px] text-slate-600 leading-relaxed pt-1 border-t border-slate-800">
          *2 avoidable batch rejections / month × ₹5 L each. All figures are team estimates for the pilot model.
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>Refreshes every 30s · live query count</span>
        <span className="text-emerald-400">margins hold at 10,000 users</span>
      </div>
    </div>
  );
}
