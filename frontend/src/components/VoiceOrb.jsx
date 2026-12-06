import { Mic, Activity, Volume2, ShieldCheck } from 'lucide-react';

/**
 * VoiceOrb Component
 * Visual states:
 * - 'listening': Cyan glowing pulsing orb
 * - 'thinking': Purple/violet rotating nebula orb
 * - 'speaking': Emerald glowing audio ripple orb
 * - 'idle': Subdued slate/cyan border orb
 */
export default function VoiceOrb({ status = 'idle', isConnected = false, onInterrupt, onToggleMic }) {
  const getOrbClasses = () => {
    switch (status) {
      case 'listening':
        return 'bg-gradient-to-tr from-cyan-600 via-sky-500 to-teal-400 orb-listening border-cyan-300';
      case 'thinking':
        return 'bg-gradient-to-tr from-purple-600 via-fuchsia-500 to-indigo-500 orb-thinking border-purple-300';
      case 'speaking':
        return 'bg-gradient-to-tr from-emerald-600 via-teal-500 to-green-400 orb-speaking border-emerald-300';
      default:
        return 'bg-slate-800/80 border-slate-700 hover:border-cyan-500/50 shadow-inner';
    }
  };

  const getStatusBadge = () => {
    switch (status) {
      case 'listening':
        return { text: 'LISTENING (EDGE MIC ACTIVE)', color: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40', icon: Mic };
      case 'thinking':
        return { text: 'GEMINI LIVE THINKING...', color: 'bg-purple-500/20 text-purple-300 border-purple-500/40', icon: Activity };
      case 'speaking':
        return { text: 'VAANIRX SPEAKING', color: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40', icon: Volume2 };
      default:
        return { text: isConnected ? 'TAP MIC TO SPEAK' : 'DISCONNECTED', color: 'bg-slate-800 text-slate-400 border-slate-700', icon: ShieldCheck };
    }
  };

  const badge = getStatusBadge();
  const Icon = badge.icon;

  return (
    <div className="relative flex flex-col items-center justify-center p-6">
      {/* Outer ambient glow rings */}
      <div className="relative flex items-center justify-center">
        {status === 'speaking' && (
          <div className="absolute w-64 h-64 rounded-full border-2 border-emerald-400/30 animate-ping opacity-40 pointer-events-none" />
        )}
        {status === 'listening' && (
          <div className="absolute w-60 h-60 rounded-full border border-cyan-400/20 animate-pulse pointer-events-none" />
        )}

        {/* Central Orb */}
        <div
          onClick={() => {
            if (status === 'speaking' && onInterrupt) {
              onInterrupt();
            } else if (onToggleMic) {
              onToggleMic();
            }
          }}
          className={`w-44 h-44 rounded-full border-4 flex items-center justify-center transition-all duration-500 cursor-pointer select-none shadow-2xl relative z-10 ${getOrbClasses()}`}
        >
          {/* Inner glass reflection */}
          <div className="absolute top-3 left-6 w-16 h-8 rounded-full bg-white/25 blur-[3px] rotate-[-25deg]" />

          {/* Core Symbol / Audio Waveform preview */}
          <div className="text-white flex flex-col items-center justify-center space-y-1">
            {status === 'listening' && (
              <div className="flex items-center space-x-1.5 h-10">
                <span className="w-1.5 bg-white rounded-full animate-bounce h-5" style={{ animationDelay: '0ms' }} />
                <span className="w-1.5 bg-white rounded-full animate-bounce h-9" style={{ animationDelay: '150ms' }} />
                <span className="w-1.5 bg-white rounded-full animate-bounce h-7" style={{ animationDelay: '300ms' }} />
                <span className="w-1.5 bg-white rounded-full animate-bounce h-10" style={{ animationDelay: '450ms' }} />
                <span className="w-1.5 bg-white rounded-full animate-bounce h-6" style={{ animationDelay: '200ms' }} />
              </div>
            )}
            {status === 'thinking' && (
              <Activity className="w-12 h-12 animate-spin text-white/90" />
            )}
            {status === 'speaking' && (
              <div className="flex items-center space-x-1.5 h-10">
                <span className="w-2 bg-white rounded-full animate-pulse h-10" />
                <span className="w-2 bg-white rounded-full animate-pulse h-7" />
                <span className="w-2 bg-white rounded-full animate-pulse h-12" />
                <span className="w-2 bg-white rounded-full animate-pulse h-8" />
                <span className="w-2 bg-white rounded-full animate-pulse h-11" />
              </div>
            )}
            {status === 'idle' && (
              <Mic className="w-12 h-12 text-slate-500" />
            )}
          </div>
        </div>
      </div>

      {/* State label badge */}
      <div className={`mt-6 inline-flex items-center space-x-2 px-4 py-1.5 rounded-full text-xs font-mono tracking-wider font-semibold border ${badge.color}`}>
        <Icon className="w-4 h-4 animate-pulse" />
        <span>{badge.text}</span>
      </div>

      {status === 'speaking' && (
        <span className="text-[11px] text-slate-400 mt-2 font-mono">
          Tap orb to barge-in / interrupt
        </span>
      )}
    </div>
  );
}
