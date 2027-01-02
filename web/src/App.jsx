import React, { useState } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import WorkspacesPage from './pages/WorkspacesPage';
import OverviewPage from './pages/OverviewPage';
import CreatePage from './pages/CreatePage';
import LibraryPage from './pages/LibraryPage';
import CalendarPage from './pages/CalendarPage';
import AnalyticsPage from './pages/AnalyticsPage';
import SettingsPage from './pages/SettingsPage';
import { WORKSPACE_MAP } from './lib/workspaces';

const AUTH_KEY = 'rgc_studio_auth_v1';
const WS_KEY = 'rgc_studio_workspace_v1';

export default function App() {
  const [authenticated, setAuthenticated] = useState(() => {
    try {
      return localStorage.getItem(AUTH_KEY) === 'true' || sessionStorage.getItem(AUTH_KEY) === 'true';
    } catch {
      return false;
    }
  });

  const [workspaceId, setWorkspaceId] = useState(() => {
    try {
      const saved = localStorage.getItem(WS_KEY);
      return saved && WORKSPACE_MAP[saved] ? saved : null;
    } catch {
      return null;
    }
  });

  const handleLogin = () => {
    localStorage.setItem(AUTH_KEY, 'true');
    setAuthenticated(true);
  };

  const handleSelectWorkspace = (id) => {
    if (!WORKSPACE_MAP[id]) return;
    localStorage.setItem(WS_KEY, id);
    setWorkspaceId(id);
  };

  const handleSwitchWorkspace = () => {
    localStorage.removeItem(WS_KEY);
    setWorkspaceId(null);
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
    setWorkspaceId(null);
    setAuthenticated(false);
  };

  const activeWorkspace = workspaceId ? WORKSPACE_MAP[workspaceId] : null;

  return (
    <Routes>
      <Route
        path="/login"
        element={authenticated ? <Navigate to={workspaceId ? '/overview' : '/workspaces'} replace /> : <LoginPage onLogin={handleLogin} />}
      />
      <Route
        path="/workspaces"
        element={
          !authenticated ? (
            <Navigate to="/login" replace />
          ) : (
            <WorkspacesPage onSelect={handleSelectWorkspace} onLogout={handleLogout} />
          )
        }
      />
      <Route
        path="/"
        element={
          !authenticated ? (
            <Navigate to="/login" replace />
          ) : !activeWorkspace ? (
            <Navigate to="/workspaces" replace />
          ) : (
            <Layout workspace={activeWorkspace} onSwitchWorkspace={handleSwitchWorkspace} />
          )
        }
      >
        <Route index element={<Navigate to="/overview" replace />} />
        <Route path="overview" element={<OverviewPage workspace={activeWorkspace} />} />
        <Route path="create" element={<CreatePage workspace={activeWorkspace} />} />
        <Route path="library" element={<LibraryPage workspace={activeWorkspace} />} />
        <Route path="calendar" element={<CalendarPage workspace={activeWorkspace} />} />
        <Route path="analytics" element={<AnalyticsPage workspace={activeWorkspace} />} />
        <Route path="settings" element={<SettingsPage workspace={activeWorkspace} />} />
      </Route>
      <Route path="*" element={<Navigate to={authenticated ? (workspaceId ? '/overview' : '/workspaces') : '/login'} replace />} />
    </Routes>
  );
}
