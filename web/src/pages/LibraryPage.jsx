import React, { useEffect, useState } from 'react';
import { Trash2, Send, Loader2 } from 'lucide-react';
import { api } from '../lib/api';

export default function LibraryPage({ workspace }) {
  const [packages, setPackages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState('');
  const [langFilter, setLangFilter] = useState('');

  const load = () => {
    setLoading(true);
    api
      .listContent({ businessId: workspace.id, language: langFilter || undefined, pageSize: 50 })
      .then((res) => setPackages(Array.isArray(res.packages) ? res.packages : []))
      .finally(() => setLoading(false));
  };

  useEffect(load, [workspace.id, langFilter]);

  const handlePush = async (id) => {
    setBusyId(id);
    try {
      await api.pushToAir(id);
      load();
    } finally {
      setBusyId('');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this content package?')) return;
    setBusyId(id);
    try {
      await api.deleteContent(id, workspace.id);
      setPackages((prev) => prev.filter((p) => p.id !== id));
    } finally {
      setBusyId('');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
          Showing content strictly for <strong>{workspace.label}</strong>
        </p>
        <select value={langFilter} onChange={(e) => setLangFilter(e.target.value)} className="input-surface px-3 py-2 text-xs font-semibold">
          <option value="">All Languages</option>
          <option value="Hinglish">Hinglish</option>
          <option value="English">English</option>
          <option value="Hindi">Hindi</option>
        </select>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => <div key={i} className="skeleton h-32" />)}
        </div>
      ) : packages.length === 0 ? (
        <div className="card-surface p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          No content packages found.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {packages.map((pkg) => (
            <div key={pkg.id} className="card-surface flex flex-col justify-between p-4">
              <div>
                <div className="mb-2 flex flex-wrap gap-2 text-[11px] font-bold">
                  <span className="rounded-full px-2.5 py-0.5" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>{pkg.content_format}</span>
                  <span className="rounded-full border px-2.5 py-0.5" style={{ borderColor: 'var(--border-color)', color: 'var(--text-muted)' }}>{pkg.language}</span>
                  <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-emerald-500">{pkg.approval_status}</span>
                </div>
                <h3 className="font-display text-base font-bold">{pkg.topic}</h3>
                <p className="mt-1 line-clamp-2 text-xs" style={{ color: 'var(--text-muted)' }}>{pkg.hook}</p>
              </div>
              <div className="mt-4 flex gap-2">
                <button onClick={() => handlePush(pkg.id)} disabled={busyId === pkg.id} className="btn-primary flex flex-1 items-center justify-center gap-1.5 px-3 py-2 text-xs">
                  {busyId === pkg.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Send className="h-3.5 w-3.5" />} Push to AIR
                </button>
                <button onClick={() => handleDelete(pkg.id)} disabled={busyId === pkg.id} className="rounded-xl border border-rose-500/40 px-3 py-2 text-rose-500 hover:bg-rose-500/10">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
