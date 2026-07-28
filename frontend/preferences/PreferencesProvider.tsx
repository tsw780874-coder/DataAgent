import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useAuth } from '../auth/AuthProvider';
import { LanguageCode, ModelId, ThemeCode, UserPreferences, userSettingsApi } from '../api/userSettingsApi';

interface PreferencesContextValue {
  preferences: UserPreferences;
  status: 'idle' | 'loading' | 'ready' | 'error';
  error: string;
  t: (key: TranslationKey) => string;
  setLanguage: (language: LanguageCode) => Promise<void>;
  setTheme: (theme: ThemeCode) => Promise<void>;
  setDefaultModel: (model: ModelId | null) => Promise<void>;
  refreshPreferences: () => Promise<void>;
}

const defaultPreferences: UserPreferences = {
  language: 'zh-CN',
  theme: 'light',
  default_model: null,
};

const PreferencesContext = createContext<PreferencesContextValue | null>(null);

export const PreferencesProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const auth = useAuth();
  const [preferences, setPreferences] = useState<UserPreferences>(defaultPreferences);
  const [status, setStatus] = useState<PreferencesContextValue['status']>('idle');
  const [error, setError] = useState('');

  const applyPreferences = (next: UserPreferences) => {
    setPreferences(next);
    document.documentElement.dataset.theme = next.theme;
    document.documentElement.lang = next.language === 'zh-CN' ? 'zh-CN' : 'en-US';
  };

  const refreshPreferences = async () => {
    if (!auth.isAuthenticated) {
      applyPreferences(defaultPreferences);
      setStatus('idle');
      return;
    }
    setStatus('loading');
    setError('');
    try {
      applyPreferences(await userSettingsApi.getPreferences());
      setStatus('ready');
    } catch (err) {
      console.error('Load user preferences failed:', err);
      setError('无法读取用户偏好设置');
      setStatus('error');
    }
  };

  const savePreferences = async (next: UserPreferences) => {
    applyPreferences(next);
    if (!auth.isAuthenticated) return;
    try {
      applyPreferences(await userSettingsApi.savePreferences(next));
      setStatus('ready');
      setError('');
    } catch (err) {
      console.error('Save user preferences failed:', err);
      setError('保存用户偏好设置失败');
      setStatus('error');
      throw err;
    }
  };

  useEffect(() => {
    void refreshPreferences();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auth.isAuthenticated, auth.user?.id]);

  const value = useMemo<PreferencesContextValue>(() => ({
    preferences,
    status,
    error,
    t(key) {
      return translations[preferences.language][key] || translations['zh-CN'][key] || key;
    },
    setLanguage(language) {
      return savePreferences({ ...preferences, language });
    },
    setTheme(theme) {
      return savePreferences({ ...preferences, theme });
    },
    setDefaultModel(model) {
      return savePreferences({ ...preferences, default_model: model });
    },
    refreshPreferences,
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [preferences, status, error]);

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
};

export function usePreferences(): PreferencesContextValue {
  const context = useContext(PreferencesContext);
  if (!context) {
    throw new Error('usePreferences must be used inside PreferencesProvider');
  }
  return context;
}

const translations = {
  'zh-CN': {
    workspace: '分析工作台',
    chat: 'AI 分析',
    reports: '报告中心',
    data: '个人数据源',
    profile: '个人中心',
    settings: '设置',
    admin: 'AI Platform Console',
    domainPlugins: '领域插件状态',
    developer: '开发者接口',
    userLoop: '用户分析闭环',
    platformAdmin: '平台管理',
    logout: '退出登录',
    userAccount: '用户账户',
    expandSidebar: '展开侧边栏',
    collapseSidebar: '折叠侧边栏',
    searchPlaceholder: '搜索分析、报告、数据源...',
    runtimeNormal: 'Agent Runtime 正常 // Trace 可用',
    navWorkspaceSubtitle: '提出问题、跟踪任务、复用报告',
    navChatSubtitle: 'Agent 规划、查询、分析与报告生成',
    navDataSubtitle: '数据库连接、Schema、采样与字段理解',
    navReportsSubtitle: '历史分析报告、洞察沉淀与导出复用',
    navProfileSubtitle: '真实账号信息与个人设置',
    navSettingsSubtitle: '模型、语言、主题与安全策略',
    forbiddenTitle: '无权限访问',
  },
  'en-US': {
    workspace: 'Workspace',
    chat: 'AI Analysis',
    reports: 'Reports',
    data: 'Data Sources',
    profile: 'Profile',
    settings: 'Settings',
    admin: 'AI Platform Console',
    domainPlugins: 'Domain Plugins',
    developer: 'Developer API',
    userLoop: 'User Analysis Loop',
    platformAdmin: 'Platform Admin',
    logout: 'Log out',
    userAccount: 'User Account',
    expandSidebar: 'Expand sidebar',
    collapseSidebar: 'Collapse sidebar',
    searchPlaceholder: 'Search analyses, reports, data sources...',
    runtimeNormal: 'Agent Runtime normal // Trace available',
    navWorkspaceSubtitle: 'Ask questions, track tasks, reuse reports',
    navChatSubtitle: 'Agent planning, querying, analysis, reporting',
    navDataSubtitle: 'Database connections, schema, samples, fields',
    navReportsSubtitle: 'Historical reports, insights, export reuse',
    navProfileSubtitle: 'Real account information and preferences',
    navSettingsSubtitle: 'Models, language, theme, and security',
    forbiddenTitle: 'Forbidden',
  },
} as const;

export type TranslationKey = keyof typeof translations['zh-CN'];
