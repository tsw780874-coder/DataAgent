import React from 'react';
import {
  BarChart3,
  BookOpen,
  Database,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Settings,
  ShieldCheck,
  User,
  X,
} from 'lucide-react';
import { useAuth } from '../auth/AuthProvider';
import { usePreferences } from '../preferences/PreferencesProvider';
import { PageView } from '../types';

interface SidebarProps {
  currentView: PageView;
  onSelectView: (view: PageView) => void;
  isCollapsed: boolean;
  setIsCollapsed: (collapsed: boolean) => void;
}

type MenuItem = {
  id: PageView;
  icon: React.ReactNode;
  label: string;
  badge?: string;
};

export const Sidebar: React.FC<SidebarProps> = ({ currentView, onSelectView, isCollapsed, setIsCollapsed }) => {
  const auth = useAuth();
  const { t } = usePreferences();

  const userMenuItems: MenuItem[] = [
    { id: 'workspace', icon: <LayoutDashboard size={18} strokeWidth={1.5} />, label: t('workspace') },
    { id: 'chat', icon: <MessageSquare size={18} strokeWidth={1.5} />, label: t('chat') },
    { id: 'analytics', icon: <BarChart3 size={18} strokeWidth={1.5} />, label: t('reports') },
    { id: 'data', icon: <Database size={18} strokeWidth={1.5} />, label: t('data') },
    { id: 'profile', icon: <User size={18} strokeWidth={1.5} />, label: t('profile') },
    { id: 'settings', icon: <Settings size={18} strokeWidth={1.5} />, label: t('settings') },
  ];

  const adminMenuItems: MenuItem[] = [
    { id: 'admin', icon: <ShieldCheck size={18} strokeWidth={1.5} />, label: t('admin'), badge: 'ADMIN' },
    { id: 'square', icon: <BarChart3 size={18} strokeWidth={1.5} />, label: t('domainPlugins'), badge: 'ADMIN' },
    { id: 'dev', icon: <BookOpen size={18} strokeWidth={1.5} />, label: t('developer'), badge: 'ADMIN' },
  ];

  const renderMenuItem = (item: MenuItem) => {
    const isActive = currentView === item.id;
    return (
      <button key={item.id} onClick={() => onSelectView(item.id)} className={`w-full flex items-center px-3 py-2.5 transition-all duration-150 group text-left ${isActive ? 'bg-black text-white font-medium shadow-none' : 'text-neutral-500 hover:text-black hover:bg-neutral-50'}`}>
        <div className={`flex items-center justify-center transition-transform ${isActive ? 'text-white' : 'text-neutral-700 group-hover:text-black'} ${isCollapsed ? 'mx-auto' : 'mr-3'}`}>
          {item.icon}
        </div>

        {!isCollapsed && (
          <div className="flex-1 flex items-center justify-between min-w-0">
            <span className="text-xs tracking-tight truncate">{item.label}</span>
            {item.badge && <span className={`text-[9px] uppercase tracking-widest px-1.5 py-0.5 font-mono ${isActive ? 'bg-neutral-800 text-neutral-200' : 'bg-neutral-100 text-neutral-500 border border-neutral-200'}`}>{item.badge}</span>}
          </div>
        )}
      </button>
    );
  };

  return (
    <aside className={`fixed left-0 top-0 h-full border-r border-neutral-100 bg-white transition-all duration-300 ease-in-out z-40 flex flex-col justify-between ${isCollapsed ? 'w-16' : 'w-64'}`}>
      <div className="flex flex-col h-full py-6">
        <div className="px-5 mb-8 flex items-center justify-between">
          {!isCollapsed ? (
            <button onClick={() => onSelectView('workspace')} className="cursor-pointer flex items-baseline space-x-1 group">
              <span className="font-bold tracking-tighter text-xl text-black">UDIA</span>
              <span className="w-1.5 h-1.5 bg-black inline-block group-hover:scale-125 transition-transform" />
            </button>
          ) : (
            <button onClick={() => onSelectView('workspace')} className="cursor-pointer font-bold tracking-tighter text-lg text-black mx-auto">U.</button>
          )}

          <button onClick={() => setIsCollapsed(!isCollapsed)} className="p-1 hover:bg-neutral-100 text-neutral-400 hover:text-black transition-colors" title={isCollapsed ? t('expandSidebar') : t('collapseSidebar')}>
            {isCollapsed ? <Menu size={16} strokeWidth={1.5} /> : <X size={16} strokeWidth={1.5} />}
          </button>
        </div>

        <nav className="flex-1 space-y-6 px-3 overflow-y-auto">
          <div className="space-y-1">
            {!isCollapsed && <div className="px-3 pb-2 text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">{t('userLoop')}</div>}
            {userMenuItems.map(renderMenuItem)}
          </div>

          {auth.isAdmin() && (
            <div className="space-y-1 border-t border-neutral-100 pt-5">
              {!isCollapsed && <div className="px-3 pb-2 text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">{t('platformAdmin')}</div>}
              {adminMenuItems.map(renderMenuItem)}
            </div>
          )}
        </nav>

        <div className="px-3 pt-4 border-t border-neutral-100">
          <button onClick={() => onSelectView('profile')} className={`w-full flex items-center p-2 hover:bg-neutral-50 transition-colors text-left ${isCollapsed ? 'justify-center' : 'space-x-3'}`}>
            <div className="w-8 h-8 bg-black text-white flex items-center justify-center text-xs font-mono font-bold shrink-0">
              <BookOpen size={16} />
            </div>
            {!isCollapsed && (
              <div className="min-w-0 flex-1">
                <p className="text-xs font-semibold text-black truncate">{auth.user?.displayName || auth.user?.username || t('userAccount')}</p>
                <p className="text-[10px] text-neutral-400 font-mono tracking-tight truncate">{auth.user?.role || 'USER'}</p>
              </div>
            )}
          </button>
          {!isCollapsed && (
            <button onClick={() => void auth.logout().finally(() => onSelectView('login'))} className="mt-2 w-full flex items-center space-x-3 p-2 text-left text-xs text-neutral-400 hover:text-black hover:bg-neutral-50 transition-colors">
              <LogOut size={15} strokeWidth={1.5} />
              <span>{t('logout')}</span>
            </button>
          )}
        </div>
      </div>
    </aside>
  );
};
