import React from 'react';

export default function SettingsPage({ workspace }) {
  return (
    <div className="card-surface space-y-4 p-6">
      <div className="flex items-center gap-4">
        <img src={workspace.portrait} alt={workspace.label} className="h-16 w-16 rounded-xl border object-cover object-top" style={{ borderColor: 'var(--border-color)' }} />
        <div>
          <h2 className="font-display text-xl font-bold">{workspace.label}</h2>
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>{workspace.subtitle} · <code>{workspace.id}</code></p>
        </div>
      </div>
      <div className="border-t pt-4 text-sm" style={{ borderColor: 'var(--border-color)', color: 'var(--text-muted)' }}>
        API Endpoint: <code>{import.meta.env.VITE_API_BASE_URL || '/api'}</code>
      </div>
    </div>
  );
}
