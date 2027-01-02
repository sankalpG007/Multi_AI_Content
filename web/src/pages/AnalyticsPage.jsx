import React, { useEffect, useState } from 'react';
import { api } from '../lib/api';

export default function AnalyticsPage({ workspace }) {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getAnalyticsOverview(workspace.id)
      .then((res) => setOverview(res))
      .finally(() => setLoading(false));
  }, [workspace.id]);

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => <div key={i} className="skeleton h-28" />)}
      </div>
    );
  }

  const metrics = [
    { label: 'Total Views', value: overview?.total_views ?? 0 },
    { label: 'Total Reach', value: overview?.total_reach ?? 0 },
    { label: 'Engagements', value: overview?.total_engagements ?? 0 },
    { label: 'Avg Engagement Rate', value: `${Number(overview?.avg_engagement_rate ?? 0).toFixed(1)}%` },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {metrics.map((m) => (
          <div key={m.label} className="card-surface p-5">
            <div className="text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>{m.label}</div>
            <div className="mt-2 text-3xl font-extrabold">{m.value}</div>
          </div>
        ))}
      </div>
      <div className="card-surface p-5">
        <h3 className="font-display text-base font-bold">Strategy Agent Feedback Loop</h3>
        <p className="mt-2 text-sm" style={{ color: 'var(--text-muted)' }}>
          {overview?.strategy_feedback_summary || 'Log post metrics to unlock data-driven recommendations for this workspace.'}
        </p>
      </div>
    </div>
  );
}
