import React, { useState } from 'react';
import { Lock } from 'lucide-react';

const EXPECTED_PASSCODE = import.meta.env.VITE_APP_PASSCODE || '';

export default function LoginPage({ onLogin }) {
  const [passcode, setPasscode] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!EXPECTED_PASSCODE || passcode.trim() === EXPECTED_PASSCODE) {
      onLogin();
    } else {
      setError('Incorrect passcode. Please try again.');
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-700 text-white">
            <Lock className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-slate-900">AI Marketing Studio</h1>
            <p className="text-xs font-medium text-slate-500">Team Access Gate</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-700">
              Team Passcode
            </label>
            <input
              type="password"
              value={passcode}
              onChange={(e) => { setPasscode(e.target.value); setError(''); }}
              placeholder={EXPECTED_PASSCODE ? 'Enter team passcode...' : 'Leave blank & click Unlock (dev mode)'}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600/20"
            />
          </div>
          {error && <p className="text-sm font-medium text-rose-600">{error}</p>}
          <button
            type="submit"
            className="w-full rounded-xl bg-blue-700 px-4 py-3 text-sm font-bold text-white hover:bg-blue-800 transition-colors"
          >
            Unlock Studio →
          </button>
        </form>
      </div>
    </div>
  );
}
