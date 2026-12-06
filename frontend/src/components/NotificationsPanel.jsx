import { useState, useEffect, useCallback } from 'react';
import { Bell, CheckCheck, RefreshCw, ArrowRightLeft, Unlock, Undo2 } from 'lucide-react';

const TYPE_CONFIG = {
  RELEASE_HOLD: {
    icon: Unlock,
    iconClass: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
    borderClass: 'border-l-emerald-500',
    label: 'Hold Released',
    labelClass: 'text-emerald-400',
  },
  DISPATCH_CREDITED: {
    icon: ArrowRightLeft,
    iconClass: 'text-sky-400 bg-sky-500/10 border-sky-500/30',
    borderClass: 'border-l-sky-500',
    label: 'Dispatch Credited',
    labelClass: 'text-sky-400',
  },
  RETURN_DISPATCH: {
    icon: Undo2,
    iconClass: 'text-violet-400 bg-violet-500/10 border-violet-500/30',
    borderClass: 'border-l-violet-500',
    label: 'Dispatch Returned',
    labelClass: 'text-violet-400',
  },
};

function timeAgo(ts) {
  if (!ts) return '';
  const diff = Math.floor((Date.now() - new Date(ts).getTime()) / 1000);
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return new Date(ts).toLocaleDateString();
}

export default function NotificationsPanel({ currentUser }) {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);
  const [unreadOnly, setUnreadOnly] = useState(false);

  const unreadCount = notifications.filter(n => !n.is_read).length;

  const fetchNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const qs = unreadOnly ? '&unread_only=true' : '';
      const uid = encodeURIComponent(currentUser?.user_id || currentUser?.id || '');
      const res = await fetch(`/api/v2/notifications?actor_role=${currentUser.role}&actor_id=${uid}${qs}`);
      if (res.ok) setNotifications(await res.json());
    } finally {
      setLoading(false);
    }
  }, [currentUser.role, currentUser?.user_id, currentUser?.id, unreadOnly]);

  useEffect(() => { fetchNotifications(); }, [fetchNotifications]);

  // Poll every 20s for new events
  useEffect(() => {
    const timer = setInterval(fetchNotifications, 20000);
    return () => clearInterval(timer);
  }, [fetchNotifications]);

  const markRead = async (notifId) => {
    await fetch(`/api/v2/notifications/${notifId}/read?actor_role=${currentUser.role}`, { method: 'POST' });
    setNotifications(prev => prev.map(n => n.notif_id === notifId ? { ...n, is_read: true } : n));
  };

  const markAllRead = async () => {
    await fetch(`/api/v2/notifications/read-all?actor_role=${currentUser.role}`, { method: 'POST' });
    setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
  };

  return (
    <div className="space-y-4">

      {/* Header bar */}
      <div className="rounded-2xl border border-slate-800 bg-slate-950/60 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-slate-900/60">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-cyan-400" />
            <span className="text-sm font-mono font-bold text-slate-200">Stock Notifications</span>
            {unreadCount > 0 && (
              <span className="px-1.5 py-0.5 rounded-full bg-cyan-500 text-[9px] text-black font-bold">
                {unreadCount} new
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={unreadOnly}
                onChange={e => setUnreadOnly(e.target.checked)}
                className="accent-cyan-500"
              />
              Unread only
            </label>
            {unreadCount > 0 && (
              <button
                onClick={markAllRead}
                className="flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 text-[11px] font-mono text-slate-300"
              >
                <CheckCheck className="w-3 h-3" /> Mark all read
              </button>
            )}
            <button onClick={fetchNotifications} className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-slate-400">
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Empty state */}
        {!loading && notifications.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16 gap-3 text-center">
            <Bell className="w-8 h-8 text-slate-700" />
            <p className="text-xs text-slate-500 font-mono">
              {unreadOnly ? 'No unread notifications.' : 'No notifications yet.'}
            </p>
            <p className="text-[11px] text-slate-600">
              Notifications appear here when stock is released from hold or dispatched to a location.
            </p>
          </div>
        )}

        {/* Notification list */}
        {notifications.length > 0 && (
          <div className="divide-y divide-slate-800/60">
            {notifications.map(n => {
              const cfg = TYPE_CONFIG[n.type] || TYPE_CONFIG.DISPATCH_CREDITED;
              const Icon = cfg.icon;
              return (
                <div
                  key={n.notif_id}
                  className={`flex gap-3 px-4 py-4 border-l-2 transition-colors ${cfg.borderClass} ${
                    n.is_read ? 'opacity-60 bg-transparent' : 'bg-slate-900/40'
                  }`}
                >
                  {/* Icon */}
                  <div className={`flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center border ${cfg.iconClass}`}>
                    <Icon className="w-4 h-4" />
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0 space-y-1.5">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <div className="flex items-center gap-2">
                        <span className={`text-[10px] font-mono font-bold uppercase tracking-wider ${cfg.labelClass}`}>
                          {cfg.label}
                        </span>
                        {!n.is_read && (
                          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 inline-block" />
                        )}
                      </div>
                      <span className="text-[10px] text-slate-500 font-mono flex-shrink-0">
                        {timeAgo(n.ts_utc)}
                      </span>
                    </div>

                    <p className="text-xs font-semibold text-slate-100">{n.title}</p>
                    <p className="text-[11px] text-slate-400 leading-relaxed">{n.detail}</p>

                    {/* Metadata pills */}
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] font-mono text-cyan-300">
                        Batch: {n.batch_id}
                      </span>
                      <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] font-mono text-slate-300">
                        {n.location_id}
                      </span>
                      <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] font-mono text-slate-300">
                        {n.qty} units
                      </span>
                      {n.destination_location_id && (
                        <span className="px-2 py-0.5 rounded bg-sky-950 border border-sky-700 text-[10px] font-mono text-sky-300">
                          → {n.destination_location_id}
                        </span>
                      )}
                      {n.destination_batch_id && (
                        <span className="px-2 py-0.5 rounded bg-sky-950 border border-sky-700 text-[10px] font-mono text-cyan-300">
                          Dest Batch: {n.destination_batch_id}
                        </span>
                      )}
                      <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] font-mono text-slate-500">
                        by {n.actor_id}
                      </span>
                    </div>
                  </div>

                  {/* Mark read button */}
                  {!n.is_read && (
                    <button
                      onClick={() => markRead(n.notif_id)}
                      title="Mark as read"
                      className="flex-shrink-0 self-start mt-1 p-1 rounded-lg hover:bg-slate-800 text-slate-600 hover:text-slate-300"
                    >
                      <CheckCheck className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Legend */}
      <div className="rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 flex flex-wrap gap-4">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-sm bg-emerald-500 opacity-70" />
          <span className="text-[11px] text-slate-400 font-mono">Hold Released — units returned to available stock</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-sm bg-sky-500 opacity-70" />
          <span className="text-[11px] text-slate-400 font-mono">Dispatch Credited — units received at destination location</span>
        </div>
      </div>

    </div>
  );
}
