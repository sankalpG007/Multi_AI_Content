import React, { useEffect, useState } from 'react';
import { CalendarDays, CheckCircle2, Trash2 } from 'lucide-react';
import { api } from '../lib/api';

export default function CalendarPage({ workspace }) {
  const [schedules, setSchedules] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api.listSchedules(workspace.id)
      .then((res) => setSchedules(Array.isArray(res.schedules) ? res.schedules : []))
      .finally(() => setLoading(false));
  };

  useEffect(load, [workspace.id]);

  const markAired = async (id) => {
    await api.updateSchedule(id, { business_id: workspace.id, status: 'aired' });
    load();
  };

  const remove = async (id) => {
    await api.deleteSchedule(id, workspace.id);
    setSchedules((prev) => prev.filter((s) => s.id !== id));
  };

  return (
    <div className="space-y-4">
      {loading ? (
        <div className="space-y-3"><div className="skeleton h-20" /><div className="skeleton h-20" /></div>
      ) : schedules.length === 0 ? (
        <div className="card-surface p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          <CalendarDays className="mx-auto mb-2 h-6 w-6" />
          No scheduled posts for <strong>{workspace.label}</strong> yet.
        </div>
      ) : (
        schedules.map((item) => (
          <div key={item.id} className="card-surface flex flex-wrap items-center justify-between gap-3 p-4">
            <div>
              <div className="text-xs font-bold" style={{ color: 'var(--accent)' }}>
                {String(item.scheduled_for || '').slice(0, 16).replace('T', ' ')} IST · {item.platform}
              </div>
              <div className="font-display text-base font-bold">{item.content_title || 'Scheduled Post'}</div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>Status: {item.status}</div>
            </div>
            <div className="flex gap-2">
              {item.status !== 'aired' && (
                <button onClick={() => markAired(item.id)} className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Mark Aired
                </button>
              )}
              <button onClick={() => remove(item.id)} className="rounded-lg border border-rose-500/40 p-1.5 text-rose-500">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
