import React, { useMemo, useState } from 'react';
import { ChevronRight, Search, UserCheck } from 'lucide-react';
import { usePreferences } from '../preferences/PreferencesProvider';
import { PageView, UserProfile } from '../types';

interface NavbarProps {
  currentView: PageView;
  onSelectView: (view: PageView) => void;
  isCollapsed: boolean;
  user: UserProfile;
}

export const Navbar: React.FC<NavbarProps> = ({ currentView, onSelectView, isCollapsed, user }) => {
  const { t } = usePreferences();
  const [showSearchModal, setShowSearchModal] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const viewTitles = useMemo<Record<PageView, { title: string; subtitle: string }>>(() => ({
    landing: { title: 'Universal Data Analyst Agent', subtitle: 'Enterprise natural-language data analysis platform' },
    login: { title: '身份认证', subtitle: '登录数据分析工作区' },
    register: { title: '创建账户', subtitle: '注册个人用户账户' },
    workspace: { title: t('workspace'), subtitle: t('navWorkspaceSubtitle') },
    chat: { title: t('chat'), subtitle: t('navChatSubtitle') },
    data: { title: t('data'), subtitle: t('navDataSubtitle') },
    analytics: { title: t('reports'), subtitle: t('navReportsSubtitle') },
    profile: { title: t('profile'), subtitle: t('navProfileSubtitle') },
    admin: { title: t('admin'), subtitle: 'Real platform tasks, data sources, reports, Trace, and Model Gateway' },
    settings: { title: t('settings'), subtitle: t('navSettingsSubtitle') },
    square: { title: t('domainPlugins'), subtitle: 'Enterprise enabled; multi-domain plugin interfaces reserved' },
    dev: { title: t('developer'), subtitle: 'Current real backend API documentation' },
    forbidden: { title: t('forbiddenTitle'), subtitle: 'Current account cannot access this page' },
  }), [t]);

  const currentInfo = viewTitles[currentView] || { title: currentView.toUpperCase(), subtitle: '' };
  const quickNav = [
    { name: t('workspace'), view: 'workspace' },
    { name: t('chat'), view: 'chat' },
    { name: t('data'), view: 'data' },
    { name: t('reports'), view: 'analytics' },
    { name: t('admin'), view: 'admin' },
    { name: t('domainPlugins'), view: 'square' },
    { name: t('settings'), view: 'settings' },
  ] satisfies { name: string; view: PageView }[];
  const keyword = searchQuery.trim().toLowerCase();
  const filteredQuickNav = quickNav.filter((item) => item.name.toLowerCase().includes(keyword) || !keyword);

  return (
    <>
      <header className={`fixed top-0 right-0 h-16 bg-white/90 backdrop-blur-md border-b border-neutral-100 z-30 transition-all duration-300 flex items-center justify-between px-6 md:px-12 ${isCollapsed ? 'left-16' : 'left-64'}`}>
        <div className="flex items-center space-x-3 min-w-0">
          <button onClick={() => onSelectView('workspace')} className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400 hover:text-black transition-colors">
            UDIA OS
          </button>
          <ChevronRight size={12} className="text-neutral-300 shrink-0" />
          <span className="text-xs font-semibold tracking-tight text-black truncate">{currentInfo.title}</span>
          <span className="hidden md:inline-block text-neutral-200">|</span>
          <span className="hidden md:inline-block text-[11px] text-neutral-400 font-light truncate">{currentInfo.subtitle}</span>
        </div>

        <div className="flex items-center space-x-4">
          <button onClick={() => setShowSearchModal(true)} className="flex items-center space-x-2 bg-neutral-50 hover:bg-neutral-100 px-3 py-1.5 border border-neutral-100 text-xs text-neutral-600 transition-colors">
            <Search size={13} className="text-neutral-400" />
            <span className="hidden sm:inline text-[11px] text-neutral-400 font-mono">{t('searchPlaceholder')}</span>
            <kbd className="hidden sm:inline-block text-[9px] bg-white border border-neutral-200 px-1 text-neutral-400 font-mono">⌘K</kbd>
          </button>

          <div className="hidden lg:flex items-center space-x-2 px-3 py-1 border border-neutral-100 text-[10px] font-mono tracking-widest text-black uppercase">
            <span className="w-1.5 h-1.5 bg-emerald-500 inline-block" />
            <span>{t('runtimeNormal')}</span>
          </div>

          <button onClick={() => onSelectView('profile')} className="flex items-center space-x-2 text-xs text-neutral-800 hover:text-black transition-colors border-l border-neutral-100 pl-4">
            <UserCheck size={16} className="text-black" />
            <span className="hidden sm:inline font-semibold">{user.name}</span>
          </button>
        </div>
      </header>

      {showSearchModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-start justify-center pt-24 px-4">
          <div className="bg-white border border-neutral-200 w-full max-w-xl shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-neutral-200 pb-3">
              <div className="flex items-center space-x-2 w-full">
                <Search size={18} className="text-neutral-400" />
                <input type="text" placeholder={t('searchPlaceholder')} value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} className="w-full text-sm focus:outline-none placeholder:text-neutral-400 font-light" autoFocus />
              </div>
              <button onClick={() => setShowSearchModal(false)} className="text-xs text-neutral-400 hover:text-black font-mono">ESC</button>
            </div>

            <div className="space-y-2 text-xs">
              <p className="text-[10px] uppercase tracking-widest text-neutral-400 font-mono">QUICK NAV</p>
              <div className="grid grid-cols-2 gap-2">
                {filteredQuickNav.map((item) => (
                  <button key={item.view} onClick={() => { onSelectView(item.view); setShowSearchModal(false); }} className="flex items-center justify-between p-2 hover:bg-neutral-50 text-left border border-neutral-100 hover:border-neutral-300 transition-all">
                    <span className="font-light text-neutral-800">{item.name}</span>
                    <ChevronRight size={12} className="text-neutral-400" />
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
