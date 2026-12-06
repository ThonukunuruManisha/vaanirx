/**
 * Offline Action Queue — Gap 2: Field Resilience
 *
 * When the device loses network connectivity, GxP actions (stock checks,
 * teach captures, etc.) are saved to localStorage. On reconnect the queue
 * is flushed to /api/offline-sync so no field action is ever lost.
 */

const QUEUE_KEY = 'vaanirx_offline_queue';

function readQueue() {
  try {
    return JSON.parse(localStorage.getItem(QUEUE_KEY) || '[]');
  } catch {
    return [];
  }
}

function writeQueue(items) {
  localStorage.setItem(QUEUE_KEY, JSON.stringify(items));
}

export function enqueueOfflineAction(actionType, payload) {
  const item = {
    offline_id: `OFL-${Date.now()}-${Math.floor(Math.random() * 9999)}`,
    action_type: actionType,
    payload,
    queued_at: new Date().toISOString()
  };
  const q = readQueue();
  q.push(item);
  writeQueue(q);
  console.warn(`[OfflineQueue] Queued action "${actionType}" (total: ${q.length})`);
  return item.offline_id;
}

export function getQueueLength() {
  return readQueue().length;
}

export async function flushOfflineQueue(onFlushed) {
  const q = readQueue();
  if (q.length === 0) return;

  try {
    const res = await fetch('/api/offline-sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(q)
    });
    if (res.ok) {
      console.log(`[OfflineQueue] Flushed ${q.length} queued action(s) to server.`);
      writeQueue([]);
      onFlushed?.(q.length);
    }
  } catch (err) {
    console.warn('[OfflineQueue] Flush failed — will retry on next reconnect.', err);
  }
}

export function setupOfflineSync(onStatusChange, onFlushed) {
  const handleOnline = () => {
    onStatusChange?.(true);
    flushOfflineQueue(onFlushed);
  };
  const handleOffline = () => {
    onStatusChange?.(false);
  };

  window.addEventListener('online', handleOnline);
  window.addEventListener('offline', handleOffline);

  // Return teardown
  return () => {
    window.removeEventListener('online', handleOnline);
    window.removeEventListener('offline', handleOffline);
  };
}
