import React, { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Sparkles,
  Library,
  CalendarDays,
  BarChart3,
  Settings,
  ArrowLeftRight,
  Menu,
  X,
} from 'lucide-react';
import { getIstGreeting } from '../lib/ist';

const NAV_ITEMS = [
  { to: '/overview', label: 'Overview', icon: LayoutDashboard },
  { to: '/create', label: 'Create Content', icon: Sparkles },
  { to: '/library', label: 'Content Library', icon: Library },
  { to: '/calendar', label: 'Content Calendar', icon: CalendarDays },
  { to: '/analytics', label: 'Analytics & Insights', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Layout({ workspace, onSwitchWorkspace }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const isNumerology = workspace.id === 'numerology';

  const currentNav = NAV_ITEMS.find((n) => location.pathname.startsWith(n.to)) || NAV_ITEMS[0];

  const handleSwitch = () => {
    onSwitchWorkspace();
    navigate('/workspaces');
  };

  return (
    <div className={`${workspace.themeClass} flex min-h-screen`}>
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col p-4 transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        style={{
          backgroundColor: 'var(--bg-sidebar)',
          borderRight: '1px solid var(--border-color)',
          color: 'var(--sidebar-text)',
        }}
      >
        {/* Unified Brand Header */}
        <div className="mb-4 rounded-xl p-3.5" style={{ background: isNumerology ? '#1C120B' : '#1E3A5F', border: '1px solid rgba(255,255,255,0.14)' }}>
          <div className="flex items-center justify-between gap-2">
            <div>
              <div className="text-sm font-extrabold tracking-wide text-white">AI MARKETING STUDIO</div>
              <div className="mt-1 inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold" style={{ background: isNumerology ? 'rgba(245,158,11,0.16)' : 'rgba(56,189,248,0.2)', color: isNumerology ? '#FBBF24' : '#BAE6FD' }}>
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: isNumerology ? '#FBBF24' : '#38BDF8' }} />
                Studio Ready
              </div>
            </div>
            <button onClick={() => setSidebarOpen(false)} className="lg:hidden text-white/80 hover:text-white">
              <X className="h-5 w-5" />
            </button>
          </div>
          <button
            onClick={() => { navigate('/create'); setSidebarOpen(false); }}
            className="btn-primary mt-3 w-full px-3 py-2 text-xs"
          >
            ✨ Create Something Amazing →
          </button>
        </div>

        {/* Navigation */}
        <div className="mb-2 px-2 text-[11px] font-bold uppercase tracking-wider" style={{ color: 'var(--sidebar-muted)' }}>
          Navigation
        </div>
        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition-all ${
                  isActive
                    ? isNumerology
                      ? 'bg-amber-500 text-[#120B07]'
                      : 'bg-blue-700 text-white'
                    : 'text-white/85 hover:bg-white/10'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Active Workspace Badge + Switch */}
        <div className="mt-4 space-y-2 border-t border-white/10 pt-4">
          <div className="flex items-center gap-2.5 rounded-xl p-2.5" style={{ background: isNumerology ? '#1C120B' : '#1E3A5F', border: '1px solid rgba(255,255,255,0.14)' }}>
            <img
              src={workspace.portrait}
              alt={workspace.label}
              className="h-10 w-10 rounded-lg border border-white/20 object-cover object-top"
            />
            <div className="min-w-0">
              <div className="truncate text-xs font-bold text-white">{workspace.label}</div>
              <div className="truncate text-[11px]" style={{ color: 'var(--sidebar-muted)' }}>{workspace.subtitle}</div>
            </div>
          </div>
          <button
            onClick={handleSwitch}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/20 px-3 py-2 text-xs font-semibold text-white hover:bg-white/10 transition-colors"
          >
            <ArrowLeftRight className="h-3.5 w-3.5" />
            Switch Workspace
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header
          className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 px-4 py-3 lg:px-8"
          style={{
            backgroundColor: isNumerology ? 'rgba(13,8,5,0.92)' : 'rgba(248,250,252,0.92)',
            backdropFilter: 'blur(8px)',
            borderBottom: '1px solid var(--border-color)',
          }}
        >
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border p-2 lg:hidden"
              style={{ borderColor: 'var(--border-color)' }}
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <div className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
                {getIstGreeting()}
              </div>
              <h1 className="font-display text-lg font-bold lg:text-xl">{currentNav.label}</h1>
            </div>
          </div>

          <div className="inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold" style={{ background: 'var(--accent-soft)', color: isNumerology ? '#FBBF24' : '#1D4ED8', border: '1px solid var(--border-color)' }}>
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            {workspace.label}
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
