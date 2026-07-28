import React, { useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './auth/AuthProvider';
import { canAccessView, isPublicView } from './auth/permissions';
import { ForbiddenState } from './components/ForbiddenState';
import { Navbar } from './components/Navbar';
import { ProtectedView } from './components/ProtectedView';
import { Sidebar } from './components/Sidebar';
import { AdminCenter } from './pages/AdminCenter';
import { AgentSquare } from './pages/AgentSquare';
import { AIChat } from './pages/AIChat';
import { AnalyticsHub } from './pages/AnalyticsHub';
import { DataCenter } from './pages/DataCenter';
import { DeveloperPortal } from './pages/DeveloperPortal';
import { Landing } from './pages/Landing';
import { Login } from './pages/Login';
import { Profile } from './pages/Profile';
import { Register } from './pages/Register';
import { Settings } from './pages/Settings';
import { Workspace } from './pages/Workspace';
import { PreferencesProvider } from './preferences/PreferencesProvider';
import { PageView, UserProfile } from './types';

function mapAuthUserToProfile(authUser: ReturnType<typeof useAuth>['user']): UserProfile {
  return {
    name: authUser?.displayName || authUser?.username || '未登录用户',
    email: authUser?.email || '',
    role: authUser?.role === 'ADMIN' ? '管理员' : '业务分析用户',
    organization: '个人工作区',
    tier: authUser ? 'Pro Architect' : 'Free Individual',
    apiKeyCount: 0,
    memoryEntries: 0,
  };
}

function AppShell() {
  const auth = useAuth();
  const [currentView, setCurrentView] = useState<PageView>('landing');
  const [pendingView, setPendingView] = useState<PageView | null>(null);
  const [isCollapsed, setIsCollapsed] = useState(false);

  const user = mapAuthUserToProfile(auth.user);

  const requestView = (view: PageView) => {
    if (view === 'forbidden') {
      setCurrentView('forbidden');
      return;
    }

    if (isPublicView(view)) {
      setCurrentView(view);
      return;
    }

    if (!auth.isAuthenticated) {
      setPendingView(view);
      setCurrentView('login');
      return;
    }

    if (!canAccessView(view, auth.user?.role)) {
      setCurrentView('forbidden');
      return;
    }

    setCurrentView(view);
  };

  useEffect(() => {
    if (auth.status !== 'authenticated') return;
    if (pendingView && canAccessView(pendingView, auth.user?.role)) {
      setCurrentView(pendingView);
      setPendingView(null);
      return;
    }
    if (currentView === 'login' || currentView === 'register') {
      setCurrentView(auth.user?.role === 'ADMIN' ? 'admin' : 'workspace');
    }
  }, [auth.status, auth.user?.role, currentView, pendingView]);

  const isFullWidthPage = currentView === 'landing' || currentView === 'login' || currentView === 'register';

  const renderBusinessView = () => {
    if (currentView === 'workspace') return <WorkspaceRoute onNavigate={requestView} />;
    if (currentView === 'chat') return <AIChat />;
    if (currentView === 'settings') return <Settings />;
    if (currentView === 'profile') return <Profile />;
    if (currentView === 'admin') {
      if (!auth.isAdmin()) return <ForbiddenState onBack={() => requestView('workspace')} />;
      return <AdminCenter />;
    }
    if (currentView === 'analytics') return <AnalyticsHub onNavigate={requestView} />;
    if (currentView === 'data') return <DataCenter />;
    if (currentView === 'square') {
      if (!auth.isAdmin()) return <ForbiddenState onBack={() => requestView('workspace')} />;
      return <AgentSquare onNavigate={requestView} />;
    }
    if (currentView === 'dev') {
      if (!auth.isAdmin()) return <ForbiddenState onBack={() => requestView('workspace')} />;
      return <DeveloperPortal />;
    }
    return <ForbiddenState onBack={() => requestView('workspace')} />;
  };

  return (
    <div className="min-h-screen bg-white text-black font-sans selection:bg-black selection:text-white">
      {!isFullWidthPage && currentView !== 'forbidden' && (
        <Sidebar currentView={currentView} onSelectView={requestView} isCollapsed={isCollapsed} setIsCollapsed={setIsCollapsed} />
      )}

      {!isFullWidthPage && currentView !== 'forbidden' && (
        <Navbar currentView={currentView} onSelectView={requestView} isCollapsed={isCollapsed} user={user} />
      )}

      <main className={`transition-all duration-300 ${isFullWidthPage || currentView === 'forbidden' ? 'w-full' : `pt-14 ${isCollapsed ? 'pl-16' : 'pl-64'}`}`}>
        {currentView === 'landing' && <Landing onNavigate={requestView} />}
        {currentView === 'login' && <Login onNavigate={requestView} />}
        {currentView === 'register' && <Register onNavigate={requestView} />}
        {currentView === 'forbidden' && <ForbiddenState onBack={() => requestView('workspace')} />}
        {!isPublicView(currentView) && currentView !== 'forbidden' && (
          <ProtectedView view={currentView} onLoginRequired={() => requestView('login')} onForbiddenBack={() => requestView('workspace')}>
            {renderBusinessView()}
          </ProtectedView>
        )}
      </main>
    </div>
  );
}

function WorkspaceRoute({ onNavigate }: { onNavigate: (view: PageView) => void }) {
  return <Workspace onNavigate={onNavigate} />;
}

export default function App() {
  return (
    <AuthProvider>
      <PreferencesProvider>
        <AppShell />
      </PreferencesProvider>
    </AuthProvider>
  );
}
