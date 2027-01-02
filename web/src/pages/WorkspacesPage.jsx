import React from 'react';
import { useNavigate } from 'react-router-dom';
import { LogOut } from 'lucide-react';
import { WORKSPACES } from '../lib/workspaces';

const AUTH_KEY = 'rgc_studio_auth_v1';
const WS_KEY = 'rgc_studio_workspace_v1';

export default function WorkspacesPage({ onSelect, onLogout }) {
  const navigate = useNavigate();

  const handleChoose = (id) => {
    onSelect(id);
    navigate('/overview');
  };

  const handleLogout = () => {
    try {
      localStorage.removeItem(AUTH_KEY);
      localStorage.removeItem(WS_KEY);
      sessionStorage.removeItem(AUTH_KEY);
      sessionStorage.removeItem(WS_KEY);
    } catch {
      // ignore storage errors
    }
    if (onLogout) onLogout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F8FAFC] p-4 sm:p-8">
      <div className="mb-8 flex w-full max-w-5xl flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="text-center sm:text-left">
          <span className="inline-block rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-blue-700">
            AI Marketing Studio
          </span>
          <h1 className="mt-3 text-3xl font-extrabold text-slate-900 sm:text-4xl">
            Choose Your Workspace
          </h1>
          <p className="mt-2 text-sm text-slate-600 sm:text-base">
            Select a brand workspace to enter its dedicated creator studio.
          </p>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          aria-label="Logout"
          className="inline-flex shrink-0 items-center justify-center gap-2 self-center rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 shadow-sm transition-colors hover:border-rose-300 hover:bg-rose-50 hover:text-rose-700 sm:self-start"
        >
          <LogOut className="h-4 w-4" />
          <span>Logout</span>
        </button>
      </div>

      <div className="grid w-full max-w-5xl grid-cols-1 gap-6 md:grid-cols-2">
        {WORKSPACES.map((ws) => {
          const isNum = ws.id === 'numerology';
          return (
            <button
              key={ws.id}
              type="button"
              onClick={() => handleChoose(ws.id)}
              className={`group overflow-hidden rounded-2xl text-left transition-all duration-200 hover:-translate-y-1 ${
                isNum
                  ? 'border border-amber-500/35 bg-[#1C120B] shadow-2xl hover:shadow-amber-500/20'
                  : 'border border-slate-200 bg-white shadow-lg hover:shadow-blue-600/15'
              }`}
            >
              <div
                className="px-6 py-4"
                style={{
                  background: isNum
                    ? 'linear-gradient(135deg, #0D0805 0%, #2B1A0E 100%)'
                    : 'linear-gradient(135deg, #0F2942 0%, #1D4ED8 100%)',
                }}
              >
                <div
                  className="text-xl font-bold"
                  style={{
                    color: isNum ? '#FEF3C7' : '#FFFFFF',
                    fontFamily: isNum ? "'Playfair Display', Georgia, serif" : "'Inter', sans-serif",
                  }}
                >
                  {ws.label}
                </div>
                <div className="text-xs font-medium" style={{ color: isNum ? '#FCD34D' : '#DBEAFE' }}>
                  {ws.subtitle}
                </div>
              </div>

              <div className="p-5">
                <div
                  className="mb-4 flex h-[300px] sm:h-[360px] w-full items-end justify-center overflow-hidden rounded-xl border"
                  style={{
                    background: isNum
                      ? 'radial-gradient(circle at 50% 35%, rgba(245,158,11,0.22) 0%, #120B07 78%)'
                      : 'linear-gradient(180deg, #EFF6FF 0%, #DBEAFE 100%)',
                    borderColor: isNum ? 'rgba(245,158,11,0.3)' : '#BFDBFE',
                  }}
                >
                  <img
                    src={ws.portrait}
                    alt={ws.label}
                    className={`h-full w-full object-contain object-bottom transition-transform duration-300 group-hover:scale-105 ${
                      isNum ? '' : 'pt-3'
                    }`}
                  />
                </div>

                <span
                  className="inline-block rounded-full px-3 py-0.5 text-[11px] font-bold uppercase tracking-wider"
                  style={{
                    background: isNum ? 'rgba(245,158,11,0.15)' : '#EFF6FF',
                    color: isNum ? '#FBBF24' : '#1D4ED8',
                    border: isNum ? '1px solid rgba(245,158,11,0.4)' : '1px solid #BFDBFE',
                  }}
                >
                  {ws.badge}
                </span>
                <p
                  className="mt-2.5 text-sm leading-relaxed"
                  style={{ color: isNum ? '#D6C7B2' : '#334155' }}
                >
                  {ws.description}
                </p>

                <div
                  className={`mt-4 py-3 text-center text-sm font-bold ${
                    isNum
                      ? 'rounded-full bg-gradient-to-r from-amber-500 to-amber-600 text-[#120B07]'
                      : 'rounded-xl bg-blue-700 text-white'
                  }`}
                >
                  Enter {ws.label} →
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
