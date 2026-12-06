import { IndianRupee, Zap, TrendingDown } from 'lucide-react';

const COST_COMPONENTS = [
  { label: 'Gemini Live audio',  value: '₹1.90', color: 'bg-blue-500',   pct: 70 },
  { label: 'Retrieval',          value: '₹0.35', color: 'bg-emerald-500', pct: 13 },
  { label: 'Text / embeddings',  value: '₹0.20', color: 'bg-amber-400',   pct: 7  },
  { label: 'Infra & logs',       value: '₹0.25', color: 'bg-rose-500',    pct: 10 },
];

const PHASES = [
  {
    phase: 'Hackathon prototype',
    scope: '1 hero use case, 4 core languages, mocked WMS / QMS / PV',
    cost: '~₹0',
    sub: 'Google Cloud credits / free tier',
    color: 'text-emerald-400',
  },
  {
    phase: 'Pilot · 90 days',
    scope: '1 cold-chain hub (120 users) + 300 MRs ≈ 56k queries / month',
    cost: '~₹2 L / month',
    sub: '+ ~₹8–10 L one-time integration',
    color: 'text-amber-400',
  },
  {
    phase: 'Scale',
    scope: '10 hubs + 5,000 MRs ≈ 7.7 L queries / month, 13 languages',
    cost: '~₹15 L / month',
    sub: '₹1.9 / query after optimisation',
    color: 'text-blue-400',
  },
];

const LEVERS = [
  { text: 'Short spoken answers; detail goes on screen', impl: true },
  { text: 'Context caching + session resumption on long shifts', impl: true },
  { text: 'Gemini Flash-Lite for background summaries', impl: true },
  { text: 'Adding a language is config, not a new model', impl: true },
];

export default function CostPanel() {
  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-md space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-800">
        <div className="flex items-center space-x-2">
          <IndianRupee className="w-4 h-4 text-amber-400" />
          <h3 className="text-xs font-mono uppercase tracking-wider font-bold text-slate-200">
            Estimated Implementation Cost
          </h3>
        </div>
        <span className="text-[9px] font-mono px-2 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-800">
          ~$0.03 · same in every language
        </span>
      </div>

      {/* Unit economics */}
      <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-3 space-y-3">
        <div className="text-[9px] font-mono uppercase tracking-wider text-slate-500">
          Unit economics · one resolved query
        </div>

        {/* Big number */}
        <div className="flex items-baseline gap-2">
          <span className="text-3xl font-bold text-amber-400 font-mono">≈ ₹2.7</span>
          <span className="text-xs text-slate-400">(~$0.03, same in every language)</span>
        </div>

        {/* Stacked bar */}
        <div className="flex h-3 rounded-full overflow-hidden gap-0.5">
          {COST_COMPONENTS.map(c => (
            <div
              key={c.label}
              className={`${c.color} h-full`}
              style={{ width: `${c.pct}%` }}
              title={`${c.label}: ${c.value}`}
            />
          ))}
        </div>

        {/* Legend */}
        <div className="space-y-1">
          {COST_COMPONENTS.map(c => (
            <div key={c.label} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${c.color}`} />
                <span className="text-[10px] text-slate-300">{c.label}</span>
              </div>
              <span className="text-[10px] font-mono font-bold text-slate-200">{c.value}</span>
            </div>
          ))}
        </div>

        <div className="text-[8px] text-slate-600 leading-relaxed">
          Assumptions: 90 s conversation (40 s user, 50 s agent), ~25 audio tokens/s, Live API at $3/$12 per 1M audio input/output tokens, +20% for context growth, ₹88 = $1
        </div>
      </div>

      {/* Phase table */}
      <div className="space-y-1.5">
        <div className="text-[9px] font-mono uppercase tracking-wider text-slate-500">Deployment phases</div>
        {PHASES.map(p => (
          <div key={p.phase} className="bg-slate-950/60 border border-slate-800 rounded-xl p-2.5 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="text-[10px] font-bold text-slate-200 font-mono">{p.phase}</div>
              <div className="text-[9px] text-slate-500 mt-0.5 leading-relaxed">{p.scope}</div>
            </div>
            <div className="flex-shrink-0 text-right">
              <div className={`text-[11px] font-bold font-mono ${p.color}`}>{p.cost}</div>
              <div className="text-[8px] text-slate-500">{p.sub}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Cost levers */}
      <div className="space-y-1.5">
        <div className="flex items-center gap-1.5">
          <TrendingDown className="w-3 h-3 text-emerald-400" />
          <div className="text-[9px] font-mono uppercase tracking-wider text-slate-500">
            Cost levers already in the design
          </div>
        </div>
        {LEVERS.map((l, i) => (
          <div key={i} className="flex items-start gap-2">
            <Zap className="w-2.5 h-2.5 text-emerald-400 mt-0.5 flex-shrink-0" />
            <span className="text-[10px] text-slate-300">{l.text}</span>
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 border-t border-slate-800/60 text-[10px] font-mono text-slate-500">
        <span>Rates from Google Cloud pricing</span>
        <span className="text-amber-400">gets cheaper at scale · ₹1.9/query</span>
      </div>
    </div>
  );
}
