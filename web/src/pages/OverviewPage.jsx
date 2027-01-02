import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, ArrowRight, ShieldCheck, FileText, Clock, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '../lib/api';

export default function OverviewPage({ workspace }) {
  const navigate = useNavigate();
  const isNum = workspace.id === 'numerology';
  const [packages, setPackages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    api
      .listContent({ businessId: workspace.id, pageSize: 50 })
      .then((res) => {
        if (!active) return;
        setPackages(Array.isArray(res.packages) ? res.packages : []);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load workspace content.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [workspace.id]);

  const draftCount = packages.filter((p) => p.approval_status === 'draft' || p.approval_status === 'pending_review').length;
  const approvedCount = packages.filter((p) => p.approval_status === 'approved').length;
  const attentionCount = packages.filter((p) => p.qc_status === 'FAIL' || p.approval_status === 'needs_revision').length;

  const kpis = isNum
    ? [
        { label: 'Total Content', value: packages.length, icon: FileText, bg: '#1E160E', border: '#F59E0B', sub: 'Workspace scripts & posts' },
        { label: 'Drafts & Pending', value: draftCount, icon: Clock, bg: '#1F1810', border: '#EAB308', sub: 'In progress or review' },
        { label: 'Approved Ready to Air', value: approvedCount, icon: CheckCircle2, bg: '#101E17', border: '#10B981', sub: 'Ready to schedule' },
        { label: 'Needs Attention', value: attentionCount, icon: AlertTriangle, bg: '#231214', border: '#F43F5E', sub: 'Revisions requested' },
      ]
    : [
        { label: 'Total Content', value: packages.length, icon: FileText, bg: '#EFF6FF', border: '#1D4ED8', sub: 'Workspace scripts & posts' },
        { label: 'Drafts & Pending', value: draftCount, icon: Clock, bg: '#FFFBEB', border: '#D97706', sub: 'In progress or review' },
        { label: 'Approved Ready to Air', value: approvedCount, icon: CheckCircle2, bg: '#ECFDF5', border: '#059669', sub: 'Ready to schedule' },
        { label: 'Needs Attention', value: attentionCount, icon: AlertTriangle, bg: '#FFF1F2', border: '#E11D48', sub: 'Revisions requested' },
      ];

  return (
    <div className="space-y-6">
      {/* Hero + Animated 3-Step Flow */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div
          className="rounded-2xl p-6 lg:col-span-2"
          style={{
            background: isNum
              ? 'linear-gradient(135deg, #1A1008 0%, #2D1B0C 55%, #4A2B0E 100%)'
              : 'linear-gradient(135deg, #0F2942 0%, #1D4ED8 100%)',
            border: isNum ? '1px solid rgba(245,158,11,0.4)' : 'none',
          }}
        >
          <span
            className="inline-block rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wider"
            style={{
              background: isNum ? 'rgba(245,158,11,0.16)' : 'rgba(186,230,253,0.18)',
              color: isNum ? '#FBBF24' : '#BAE6FD',
            }}
          >
            {isNum ? '✦ Numerology & Sacred Geometry' : workspace.studioName}
          </span>
          <h2
            className="font-display mt-3 text-2xl font-bold sm:text-3xl"
            style={{ color: isNum ? '#FEF3C7' : '#FFFFFF' }}
          >
            {workspace.studioName}
          </h2>
          <p className="mt-2 text-sm" style={{ color: isNum ? '#E5D5C0' : '#E0F2FE' }}>
            Active Workspace: {workspace.label} ({workspace.domain}) · Fast generation, editable slides, and IST scheduling.
          </p>
        </div>

        <div className="card-surface flex flex-col justify-between p-5" style={{ borderTop: `3px solid ${isNum ? '#F59E0B' : '#1D4ED8'}` }}>
          <div className="text-xs font-bold uppercase tracking-wider" style={{ color: isNum ? '#FBBF24' : '#1D4ED8' }}>
            End-to-End Studio Flow
          </div>
          <div className="my-3 flex flex-wrap items-center gap-2 text-xs font-bold">
            <span className="rounded-lg border px-2.5 py-1.5" style={{ borderColor: 'var(--border-color)' }}>1. CREATE</span>
            <span className="flow-arrow" style={{ color: 'var(--accent)' }}>→</span>
            <span className="rounded-lg border px-2.5 py-1.5" style={{ borderColor: 'var(--border-color)' }}>2. EDIT</span>
            <span className="flow-arrow" style={{ color: 'var(--accent)' }}>→</span>
            <span className="rounded-lg px-2.5 py-1.5" style={{ background: 'var(--accent)', color: 'var(--accent-text)' }}>3. PUSH TO AIR</span>
          </div>
          <button onClick={() => navigate('/create')} className="btn-primary flex w-full items-center justify-center gap-2 px-4 py-2.5 text-xs">
            <Sparkles className="h-3.5 w-3.5" /> Create New Content
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {loading
          ? [1, 2, 3, 4].map((i) => <div key={i} className="skeleton h-28" />)
          : kpis.map(({ label, value, icon: Icon, bg, border, sub }) => (
              <div
                key={label}
                className="flex min-h-[120px] flex-col justify-between rounded-2xl border p-4"
                style={{ backgroundColor: bg, borderColor: 'var(--border-color)', borderTop: `4px solid ${border}` }}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider" style={{ color: isNum ? '#D6C7B2' : '#475569' }}>
                    {label}
                  </span>
                  <Icon className="h-4 w-4" style={{ color: border }} />
                </div>
                <div className="text-3xl font-extrabold" style={{ color: isNum ? '#FEF3C7' : '#0F172A' }}>{value}</div>
                <div className="text-xs" style={{ color: isNum ? '#D6C7B2' : '#64748B' }}>{sub}</div>
              </div>
            ))}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-500">
          {error}
        </div>
      )}

      {/* Main 2-Column Section */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-lg font-bold">Latest Content</h3>
            <button onClick={() => navigate('/library')} className="inline-flex items-center gap-1 text-xs font-semibold" style={{ color: 'var(--accent)' }}>
              View Library <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          {loading ? (
            <div className="space-y-3">
              <div className="skeleton h-28" />
              <div className="skeleton h-28" />
            </div>
          ) : packages.length === 0 ? (
            <div className="card-surface p-6 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
              No content created for {workspace.label} yet. Click <strong>Create New Content</strong> to start.
            </div>
          ) : (
            packages.slice(0, 4).map((pkg) => (
              <div key={pkg.id} className="card-surface p-4">
                <div className="mb-2 flex flex-wrap gap-2 text-[11px] font-bold">
                  <span className="rounded-full px-2.5 py-0.5" style={{ background: 'var(--accent-soft)', color: isNum ? '#FBBF24' : '#1D4ED8' }}>
                    {pkg.platform} · {pkg.content_format}
                  </span>
                  <span className="rounded-full border px-2.5 py-0.5" style={{ borderColor: 'var(--border-color)', color: 'var(--text-muted)' }}>
                    {pkg.language}
                  </span>
                  <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-emerald-500">
                    {pkg.approval_status}
                  </span>
                </div>
                <div className="font-display text-base font-bold">{pkg.topic}</div>
                <p className="mt-1 line-clamp-2 text-xs" style={{ color: 'var(--text-muted)' }}>{pkg.hook}</p>
              </div>
            ))
          )}
        </div>

        {/* Brand Safety Guardrails (2x2) */}
        <div className="card-surface h-fit p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display flex items-center gap-2 text-base font-bold">
              <ShieldCheck className="h-4 w-4 text-emerald-500" /> Brand Safety Rules
            </h3>
            <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[10px] font-bold text-emerald-500">
              Verified
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            {(isNum
              ? ['Traditional framing', 'No guaranteed outcomes', 'Respectful tone', 'Brand-aligned CTA']
              : ['No invented prices', 'No fake RERA IDs', 'No guaranteed ROI', 'Fact-checked copy']
            ).map((rule) => (
              <div
                key={rule}
                className="rounded-xl border p-2.5 font-medium"
                style={{ borderColor: 'var(--border-color)', color: 'var(--text-muted)' }}
              >
                ✓ {rule}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
