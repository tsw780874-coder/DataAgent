import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Key,
  Layers,
  Loader2,
  Moon,
  RefreshCw,
  Route,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import { useAuth } from '../auth/AuthProvider';
import { BackendModelHealth, BackendModelInfo, BackendModelRoute, modelApi } from '../api/modelApi';
import { ChangePasswordPayload, LanguageCode, ModelId, ThemeCode, userSettingsApi } from '../api/userSettingsApi';
import { usePreferences } from '../preferences/PreferencesProvider';

type SettingsTab = 'models' | 'preferences' | 'security';

const taskTypeLabels: Record<string, string> = {
  simple: '简单任务',
  normal_analysis: '普通分析',
  complex_reasoning: '复杂推理',
};

const modelLabels: Record<ModelId, string> = {
  'deepseek-v4-pro': 'DeepSeek V4 Pro',
  'deepseek-v4-flash': 'DeepSeek V4 Flash',
  'qwen3.6-flash': 'Qwen 3.6 Flash',
  'glm-4.7-flash': 'GLM 4.7 Flash',
  groq: 'Groq',
};

export const Settings: React.FC = () => {
  const auth = useAuth();
  const preferences = usePreferences();
  const [activeTab, setActiveTab] = useState<SettingsTab>('models');
  const [models, setModels] = useState<BackendModelInfo[]>([]);
  const [routes, setRoutes] = useState<Record<string, BackendModelRoute>>({});
  const [health, setHealth] = useState<BackendModelHealth | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [testingModel, setTestingModel] = useState<string | null>(null);
  const [savingModel, setSavingModel] = useState(false);
  const [testResult, setTestResult] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [passwordForm, setPasswordForm] = useState<ChangePasswordPayload>({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });

  const defaultModel = preferences.preferences.default_model;
  const configuredModelIds = useMemo(() => new Set(health?.configured_model_ids || []), [health]);

  const loadSettings = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [modelResponse, routeResponse, healthResponse] = await Promise.all([
        modelApi.list(),
        modelApi.routes(),
        modelApi.health(),
      ]);
      setModels(modelResponse);
      setRoutes(routeResponse);
      setHealth(healthResponse);
    } catch (err) {
      console.error('Load model settings failed:', err);
      setError('无法读取真实模型网关配置。请确认后端服务已启动，并且当前账号已登录。');
    } finally {
      setIsLoading(false);
    }
  };

  const runModelTest = async (modelId: string) => {
    setTestingModel(modelId);
    setTestResult('');
    setError('');
    try {
      const response = await modelApi.test(modelId);
      setTestResult(`${response.model} / ${response.provider} 连通成功：${response.content_preview}`);
    } catch (err) {
      console.error('Model ping failed:', err);
      setError('模型连通性测试失败。请检查该模型 API Key、网络、模型别名和供应商接口。');
    } finally {
      setTestingModel(null);
    }
  };

  const saveDefaultModel = async (modelId: ModelId | null) => {
    setSavingModel(true);
    setNotice('');
    setError('');
    try {
      await modelApi.saveDefault(modelId);
      await preferences.setDefaultModel(modelId);
      await loadSettings();
      setNotice(modelId ? `当前主 AI 已切换为 ${modelLabels[modelId]}` : '已恢复后端自动模型路由');
    } catch (err) {
      console.error('Save default model failed:', err);
      setError('保存当前主 AI 失败。');
    } finally {
      setSavingModel(false);
    }
  };

  const saveLanguage = async (language: LanguageCode) => {
    setNotice('');
    await preferences.setLanguage(language);
    setNotice(language === 'zh-CN' ? '语言已切换为中文' : 'Language switched to English');
  };

  const saveTheme = async (theme: ThemeCode) => {
    setNotice('');
    await preferences.setTheme(theme);
    setNotice(theme === 'dark' ? '外观主题已切换为深色' : '外观主题已切换为浅色');
  };

  const changePassword = async (event: React.FormEvent) => {
    event.preventDefault();
    setNotice('');
    setError('');
    try {
      await userSettingsApi.changePassword(passwordForm);
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
      setNotice('密码已修改。出于安全考虑，后端已撤销旧 refresh token，请在其他设备重新登录。');
    } catch (err) {
      console.error('Change password failed:', err);
      setError('修改密码失败。请确认当前密码正确，且两次新密码一致。');
    }
  };

  useEffect(() => {
    void loadSettings();
  }, []);

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-6xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">SYSTEM SETTINGS // REAL USER PREFERENCES</span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">{preferences.t('settings')}</h1>
          <p className="text-xs text-neutral-500 font-light mt-1">
            模型、语言、主题、密码策略均接入真实后端 API，并持久化到当前用户账号。
          </p>
        </div>

        <button onClick={loadSettings} disabled={isLoading} className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-40 flex items-center gap-2">
          <RefreshCw size={13} className={isLoading ? 'animate-spin' : ''} />
          刷新真实配置
        </button>
      </div>

      {error && <StatusBox tone="error" icon={<AlertTriangle size={14} />} message={error} />}
      {notice && <StatusBox tone="success" icon={<CheckCircle2 size={14} />} message={notice} />}
      {testResult && <StatusBox tone="dark" icon={<CheckCircle2 size={14} />} message={testResult} />}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-px bg-neutral-100 border border-neutral-100">
        <MetricCard label="模型总数" value={String(health?.total_models ?? '-')} />
        <MetricCard label="已配置 Key" value={String(health?.configured_models ?? '-')} />
        <MetricCard label="网关状态" value={health?.status === 'ok' ? 'OK' : 'DEGRADED'} />
        <MetricCard label="当前主 AI" value={defaultModel ? modelLabels[defaultModel] : 'AUTO'} />
      </div>

      <div className="flex border-b border-neutral-200 space-x-8 text-xs font-mono overflow-x-auto">
        <TabButton active={activeTab === 'models'} onClick={() => setActiveTab('models')} icon={<Layers size={14} />} label="AI 模型管理" />
        <TabButton active={activeTab === 'preferences'} onClick={() => setActiveTab('preferences')} icon={<Moon size={14} />} label="语言与外观" />
        <TabButton active={activeTab === 'security'} onClick={() => setActiveTab('security')} icon={<ShieldCheck size={14} />} label="安全策略" />
      </div>

      {activeTab === 'models' && (
        <div className="space-y-6">
          <div className="border border-neutral-200 bg-neutral-50 p-5 flex gap-3 text-xs text-neutral-600">
            <Route size={15} className="text-neutral-500 shrink-0" />
            <p>
              “当前主 AI”是用户级覆盖策略。选择后，后端 `/models/routes` 会将该模型作为各类任务 primary；选择 Auto 则恢复 GLM/DeepSeek/Qwen/Groq 的自动路由。
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <button
              onClick={() => void saveDefaultModel(null)}
              disabled={savingModel}
              className={`border bg-white p-6 text-left hover:border-black transition-all ${defaultModel === null ? 'border-black' : 'border-neutral-200'}`}
            >
              <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">AUTO ROUTER</span>
              <h3 className="text-xl font-bold tracking-tight mt-1">自动模型路由</h3>
              <p className="text-xs text-neutral-500 font-light mt-3">简单任务走 GLM 4.7 Flash，Groq 作为备用；普通分析走 DeepSeek Flash，复杂推理走 DeepSeek Pro。</p>
            </button>

            {models.map((model) => {
              const modelId = model.id as ModelId;
              const selected = defaultModel === modelId;
              return (
                <div key={model.id} className={`border bg-white p-6 space-y-4 ${selected ? 'border-black' : 'border-neutral-200'}`}>
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{model.provider}</span>
                      <h3 className="text-xl font-bold tracking-tight mt-1">{model.display_name}</h3>
                      <p className="text-xs font-mono text-neutral-500 mt-1">{model.id}</p>
                    </div>
                    <span className={`text-[10px] font-mono px-2 py-0.5 border ${model.api_key_configured ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-red-50 text-red-700 border-red-200'}`}>
                      {model.api_key_configured ? 'KEY 已配置' : 'KEY 缺失'}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-3 text-xs font-mono text-neutral-600">
                    <div className="bg-neutral-50 border border-neutral-100 p-3">任务: {model.task_profile}</div>
                    <div className="bg-neutral-50 border border-neutral-100 p-3">重试: {model.max_retries}</div>
                    <div className="bg-neutral-50 border border-neutral-100 p-3">超时: {model.timeout_seconds}s</div>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => void saveDefaultModel(modelId)} disabled={savingModel || !configuredModelIds.has(model.id)} className="bg-black text-white px-4 py-2 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30">
                      {selected ? '当前主 AI' : '设为主 AI'}
                    </button>
                    <button onClick={() => void runModelTest(model.id)} disabled={!auth.isAdmin() || !model.api_key_configured || testingModel !== null} className="border border-neutral-300 px-4 py-2 text-xs font-mono hover:border-black disabled:opacity-30 flex items-center gap-2">
                      {testingModel === model.id && <Loader2 size={13} className="animate-spin" />}
                      管理员连通测试
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="space-y-4">
            <h3 className="text-sm font-bold">当前后端路由</h3>
            {(Object.entries(routes) as Array<[string, BackendModelRoute]>).map(([taskType, route]) => (
              <div key={taskType} className="border border-neutral-200 bg-white p-5">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{taskType}</span>
                    <h4 className="text-base font-bold mt-1">{taskTypeLabels[taskType] || taskType}</h4>
                  </div>
                  <div className="text-xs font-mono text-neutral-600">
                    主模型：<span className="text-black font-bold">{route.primary_model}</span>
                    {route.manual_override && <span className="ml-2 text-emerald-700">USER OVERRIDE</span>}
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  {route.candidates.map((candidate, index) => (
                    <span key={`${taskType}-${candidate}-${index}`} className="border border-neutral-200 bg-neutral-50 px-3 py-1 text-xs font-mono">
                      {index === 0 ? 'primary' : `fallback ${index}`} / {candidate}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'preferences' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <PreferenceCard title="语言切换" description="控制核心导航、设置页和个人中心的中英文显示。">
            <div className="grid grid-cols-2 gap-3">
              <ChoiceButton active={preferences.preferences.language === 'zh-CN'} onClick={() => void saveLanguage('zh-CN')}>中文</ChoiceButton>
              <ChoiceButton active={preferences.preferences.language === 'en-US'} onClick={() => void saveLanguage('en-US')}>English</ChoiceButton>
            </div>
          </PreferenceCard>

          <PreferenceCard title="外观主题" description="主题持久化到当前账号，并在应用根节点全局生效。">
            <div className="grid grid-cols-2 gap-3">
              <ChoiceButton active={preferences.preferences.theme === 'light'} onClick={() => void saveTheme('light')} icon={<Sun size={14} />}>浅色</ChoiceButton>
              <ChoiceButton active={preferences.preferences.theme === 'dark'} onClick={() => void saveTheme('dark')} icon={<Moon size={14} />}>深色</ChoiceButton>
            </div>
          </PreferenceCard>
        </div>
      )}

      {activeTab === 'security' && (
        <form onSubmit={changePassword} className="border border-neutral-200 bg-white p-6 space-y-5 max-w-xl">
          <div>
            <h3 className="text-lg font-bold tracking-tight">修改密码</h3>
            <p className="text-xs text-neutral-500 font-light mt-1">
              后端会校验当前密码，写入新的密码哈希，并撤销当前用户旧 refresh token。
            </p>
          </div>
          <PasswordInput label="当前密码" value={passwordForm.current_password} onChange={(value) => setPasswordForm((current) => ({ ...current, current_password: value }))} />
          <PasswordInput label="新密码" value={passwordForm.new_password} onChange={(value) => setPasswordForm((current) => ({ ...current, new_password: value }))} />
          <PasswordInput label="确认新密码" value={passwordForm.confirm_password} onChange={(value) => setPasswordForm((current) => ({ ...current, confirm_password: value }))} />
          <button disabled={!passwordForm.current_password || !passwordForm.new_password || passwordForm.new_password !== passwordForm.confirm_password} className="bg-black text-white px-5 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30">
            保存新密码
          </button>
        </form>
      )}

      <div className="border border-neutral-200 bg-neutral-50 p-5 flex gap-3 text-xs text-neutral-600">
        <Key size={15} className="text-neutral-500 shrink-0" />
        <p>
          API Key 只从后端环境变量读取，前端只接收“是否已配置”。请继续通过 <code className="font-mono text-black">.env</code> 管理密钥，不要在前端保存模型密钥。
        </p>
      </div>
    </div>
  );
};

function StatusBox({ tone, icon, message }: { tone: 'error' | 'success' | 'dark'; icon: React.ReactNode; message: string }) {
  const className = tone === 'error'
    ? 'border-red-200 bg-red-50 text-red-700'
    : tone === 'success'
      ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
      : 'border-neutral-900 bg-neutral-900 text-white';
  return <div className={`p-4 border text-xs font-light flex gap-2 ${className}`}>{icon}<span>{message}</span></div>;
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return <div className="bg-white p-6"><div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{label}</div><div className="text-3xl font-light font-mono mt-4 truncate">{value}</div></div>;
}

function TabButton({ active, onClick, icon, label }: { active: boolean; onClick: () => void; icon: React.ReactNode; label: string }) {
  return (
    <button onClick={onClick} className={`flex items-center space-x-2 py-3 border-b-2 transition-all whitespace-nowrap ${active ? 'border-black text-black font-bold' : 'border-transparent text-neutral-400 hover:text-black'}`}>
      {icon}
      <span>{label}</span>
    </button>
  );
}

function PreferenceCard({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return <div className="border border-neutral-200 bg-white p-6 space-y-5"><div><h3 className="text-lg font-bold">{title}</h3><p className="text-xs text-neutral-500 font-light mt-1">{description}</p></div>{children}</div>;
}

function ChoiceButton({ active, onClick, icon, children }: { active: boolean; onClick: () => void; icon?: React.ReactNode; children: React.ReactNode }) {
  return <button onClick={onClick} className={`border px-4 py-3 text-xs font-mono uppercase tracking-widest flex items-center justify-center gap-2 ${active ? 'border-black bg-black text-white' : 'border-neutral-300 bg-white hover:border-black'}`}>{icon}{children}</button>;
}

function PasswordInput({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="block space-y-2">
      <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-500">{label}</span>
      <input type="password" value={value} onChange={(event) => onChange(event.target.value)} className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs focus:outline-none focus:border-black" />
    </label>
  );
}
