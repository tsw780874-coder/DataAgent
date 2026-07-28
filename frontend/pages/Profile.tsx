import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  CreditCard,
  FileText,
  Key,
  ShieldCheck,
  Trash2,
  User,
} from 'lucide-react';
import { useAuth } from '../auth/AuthProvider';
import { ComplianceDocument, UserAgreement, complianceApi } from '../api/complianceApi';
import { BackendMemoryItem, memoryApi } from '../api/memoryApi';
import { userSettingsApi } from '../api/userSettingsApi';
import { usePreferences } from '../preferences/PreferencesProvider';

type ProfileTab = 'info' | 'memory' | 'agreements' | 'orders';

export const Profile: React.FC = () => {
  const auth = useAuth();
  const preferences = usePreferences();
  const [activeTab, setActiveTab] = useState<ProfileTab>('info');
  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [memories, setMemories] = useState<BackendMemoryItem[]>([]);
  const [documents, setDocuments] = useState<ComplianceDocument[]>([]);
  const [agreements, setAgreements] = useState<UserAgreement[]>([]);
  const [memoryForm, setMemoryForm] = useState({ key: '', value: '', category: 'User Preference' });
  const user = auth.user;

  useEffect(() => {
    setDisplayName(user?.displayName || user?.username || '');
    setEmail(user?.email || '');
  }, [user?.displayName, user?.email, user?.username]);

  useEffect(() => {
    void loadProfileResources();
  }, []);

  const acceptedByDocumentId = useMemo(() => new Map(agreements.map((agreement) => [agreement.document_id, agreement])), [agreements]);

  const loadProfileResources = async () => {
    try {
      const [memoryItems, docs, signed] = await Promise.all([
        memoryApi.list(),
        complianceApi.listDocuments(),
        complianceApi.listMyAgreements(),
      ]);
      setMemories(memoryItems);
      setDocuments(docs);
      setAgreements(signed);
    } catch (err) {
      console.error('Load profile resources failed:', err);
      setError('无法读取 Memory 或协议合规数据，请确认后端服务已启动。');
    }
  };

  const saveProfile = async (event: React.FormEvent) => {
    event.preventDefault();
    setNotice('');
    setError('');
    setIsSaving(true);
    try {
      await userSettingsApi.updateProfile({ displayName: displayName.trim(), email: email.trim() });
      await auth.loadCurrentUser();
      setNotice('个人资料已保存。');
    } catch (err) {
      console.error('Update profile failed:', err);
      setError('保存个人资料失败，请检查邮箱格式，或确认该邮箱未被其他账号使用。');
    } finally {
      setIsSaving(false);
    }
  };

  const createMemory = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!memoryForm.key.trim() || !memoryForm.value.trim()) return;
    setNotice('');
    setError('');
    try {
      await memoryApi.create({
        key: memoryForm.key.trim(),
        value: memoryForm.value.trim(),
        category: memoryForm.category,
        source: 'profile',
        confidence: 1,
      });
      setMemoryForm({ key: '', value: '', category: memoryForm.category });
      await loadProfileResources();
      setNotice('Memory 已保存。');
    } catch (err) {
      console.error('Create memory failed:', err);
      setError('保存 Memory 失败。');
    }
  };

  const toggleMemory = async (item: BackendMemoryItem) => {
    await memoryApi.update(item.id, { enabled: !item.enabled });
    await loadProfileResources();
  };

  const deleteMemory = async (item: BackendMemoryItem) => {
    await memoryApi.remove(item.id);
    await loadProfileResources();
  };

  const acceptDocument = async (document: ComplianceDocument) => {
    setNotice('');
    setError('');
    try {
      await complianceApi.accept(document.id);
      await loadProfileResources();
      setNotice(`已签署：${document.title}。`);
    } catch (err) {
      console.error('Accept compliance document failed:', err);
      setError('签署协议失败，请稍后重试。');
    }
  };

  const display = user?.displayName || user?.username || '未登录用户';
  const initials = display.slice(0, 2).toUpperCase();

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-6xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="flex items-center space-x-5">
          <div className="w-16 h-16 bg-black text-white flex items-center justify-center font-mono text-xl font-bold">
            {initials}
          </div>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-3xl font-bold tracking-tighter">{display}</h1>
              <span className="text-[10px] font-mono bg-black text-white px-2 py-0.5 uppercase tracking-widest">
                {user?.role || 'UNKNOWN'}
              </span>
            </div>
            <p className="text-xs text-neutral-500 font-light mt-1">
              账户、Memory、协议签署记录均来自真实后端 API。
            </p>
          </div>
        </div>
      </div>

      {notice && <StatusBox tone="success" icon={<CheckCircle2 size={14} />} message={notice} />}
      {error && <StatusBox tone="error" icon={<AlertTriangle size={14} />} message={error} />}

      <div className="flex border-b border-neutral-200 space-x-8 text-xs font-mono overflow-x-auto">
        <TabButton active={activeTab === 'info'} onClick={() => setActiveTab('info')} icon={<User size={14} />} label={preferences.t('profile')} />
        <TabButton active={activeTab === 'memory'} onClick={() => setActiveTab('memory')} icon={<Brain size={14} />} label={`Memory (${memories.length})`} />
        <TabButton active={activeTab === 'agreements'} onClick={() => setActiveTab('agreements')} icon={<FileText size={14} />} label="协议与合规" />
        <TabButton active={activeTab === 'orders'} onClick={() => setActiveTab('orders')} icon={<CreditCard size={14} />} label="订阅与账单" />
      </div>

      {activeTab === 'info' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <form onSubmit={saveProfile} className="lg:col-span-2 border border-neutral-200 bg-white p-6 space-y-5">
            <div>
              <h3 className="text-sm font-bold">账户资料</h3>
              <p className="text-xs text-neutral-500 font-light mt-1">
                用户名暂不开放修改，避免影响历史任务、报告和审计日志关联。
              </p>
            </div>

            <ReadOnlyField label="用户 ID" value={user?.id || '-'} />
            <ReadOnlyField label="用户名" value={user?.username || '-'} />
            <EditableField label="显示名称" value={displayName} onChange={setDisplayName} />
            <EditableField label="邮箱" value={email} onChange={setEmail} />
            <ReadOnlyField label="角色" value={user?.role || '-'} />

            <button disabled={isSaving || !displayName.trim() || !email.trim()} className="bg-black text-white px-5 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30">
              {isSaving ? '保存中...' : '保存个人资料'}
            </button>
          </form>

          <div className="space-y-4">
            <div className="border border-neutral-200 bg-neutral-50 p-5">
              <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">权限范围</div>
              <div className="mt-4 text-2xl font-light font-mono">{user?.role === 'ADMIN' ? 'ADMIN' : 'USER'}</div>
              <p className="text-xs text-neutral-500 font-light mt-3">
                {user?.role === 'ADMIN'
                  ? '可访问管理员控制台和全部业务页面。'
                  : '可访问工作台、AI 分析、报告、数据源、个人中心和设置。'}
              </p>
            </div>

            <div className="border border-neutral-200 bg-white p-5 flex gap-3">
              <Key size={15} className="text-neutral-500 shrink-0 mt-0.5" />
              <p className="text-xs text-neutral-500 font-light leading-relaxed">
                前端不会显示 Access Token 或 Refresh Token。Token 仅由 AuthProvider 管理，用于请求真实后端 API。
              </p>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'memory' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <form onSubmit={createMemory} className="border border-neutral-200 bg-white p-6 space-y-4">
            <div>
              <h3 className="text-sm font-bold">新增 Memory</h3>
              <p className="text-xs text-neutral-500 font-light mt-1">这些长期记忆会保存到后端，后续可接入 Agent Runtime 上下文。</p>
            </div>
            <EditableField label="Key" value={memoryForm.key} onChange={(value) => setMemoryForm((form) => ({ ...form, key: value }))} />
            <EditableField label="Value" value={memoryForm.value} onChange={(value) => setMemoryForm((form) => ({ ...form, value }))} />
            <label className="block space-y-2">
              <span className="text-[10px] font-mono uppercase text-neutral-500 block">Category</span>
              <select value={memoryForm.category} onChange={(event) => setMemoryForm((form) => ({ ...form, category: event.target.value }))} className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs text-black focus:outline-none focus:border-black">
                <option>User Preference</option>
                <option>Domain Fact</option>
                <option>Workflow Constraint</option>
                <option>Entity Mapping</option>
              </select>
            </label>
            <button className="w-full bg-black text-white px-5 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30" disabled={!memoryForm.key.trim() || !memoryForm.value.trim()}>
              保存 Memory
            </button>
          </form>

          <div className="lg:col-span-2 space-y-3">
            {memories.length === 0 ? (
              <EmptyPanel icon={<Brain size={18} />} title="暂无 Memory" description="当前账号还没有保存长期记忆。" />
            ) : memories.map((item) => (
              <div key={item.id} className="border border-neutral-200 bg-white p-5 space-y-3">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{item.category}</div>
                    <h4 className="text-sm font-bold mt-1">{item.key}</h4>
                  </div>
                  <div className="flex items-center gap-2">
                    <button onClick={() => void toggleMemory(item)} className={`px-3 py-1 text-[10px] font-mono border ${item.enabled ? 'border-emerald-300 text-emerald-700 bg-emerald-50' : 'border-neutral-300 text-neutral-500 bg-neutral-50'}`}>
                      {item.enabled ? 'ENABLED' : 'DISABLED'}
                    </button>
                    <button onClick={() => void deleteMemory(item)} className="p-2 border border-neutral-200 hover:border-red-300 hover:text-red-600">
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>
                <p className="text-sm text-neutral-700 font-light leading-relaxed whitespace-pre-wrap">{item.value}</p>
                <div className="text-[10px] font-mono text-neutral-400">confidence {(item.confidence * 100).toFixed(0)}% // updated {formatDate(item.updated_at)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'agreements' && (
        <div className="space-y-4">
          {documents.map((document) => {
            const agreement = acceptedByDocumentId.get(document.id);
            return (
              <div key={document.id} className="border border-neutral-200 bg-white p-6 space-y-3">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{document.code} / v{document.version}</div>
                    <h3 className="text-lg font-bold mt-1">{document.title}</h3>
                  </div>
                  {agreement ? (
                    <span className="text-[10px] font-mono bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1">
                      已签署 {formatDate(agreement.accepted_at)}
                    </span>
                  ) : (
                    <button onClick={() => void acceptDocument(document)} className="bg-black text-white px-4 py-2 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800">
                      同意并签署
                    </button>
                  )}
                </div>
                <p className="text-sm text-neutral-600 font-light leading-relaxed">{document.content}</p>
              </div>
            );
          })}
        </div>
      )}

      {activeTab === 'orders' && (
        <EmptyPanel
          icon={<CreditCard size={18} />}
          title="订阅与账单待接入"
          description="当前项目尚未实现 Billing / Invoice / Subscription 后端模块，因此这里不展示虚构订单或套餐。"
        />
      )}
    </div>
  );
};

function StatusBox({ tone, icon, message }: { tone: 'error' | 'success'; icon: React.ReactNode; message: string }) {
  const className = tone === 'error' ? 'border-red-200 bg-red-50 text-red-700' : 'border-emerald-200 bg-emerald-50 text-emerald-700';
  return <div className={`p-4 border text-xs font-light flex gap-2 ${className}`}>{icon}<span>{message}</span></div>;
}

function TabButton({ active, onClick, icon, label }: { active: boolean; onClick: () => void; icon: React.ReactNode; label: string }) {
  return (
    <button onClick={onClick} className={`flex items-center space-x-2 py-3 border-b-2 transition-all whitespace-nowrap ${active ? 'border-black text-black font-bold' : 'border-transparent text-neutral-400 hover:text-black'}`}>
      {icon}
      <span>{label}</span>
    </button>
  );
}

function ReadOnlyField({ label, value }: { label: string; value: string }) {
  return <div className="space-y-2"><label className="text-[10px] font-mono uppercase text-neutral-500 block">{label}</label><div className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs text-black font-mono break-all">{value}</div></div>;
}

function EditableField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="block space-y-2"><span className="text-[10px] font-mono uppercase text-neutral-500 block">{label}</span><input value={value} onChange={(event) => onChange(event.target.value)} className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs text-black focus:outline-none focus:border-black" /></label>;
}

function EmptyPanel({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return (
    <div className="border border-dashed border-neutral-300 bg-neutral-50 p-8 space-y-3 max-w-3xl">
      <div className="w-10 h-10 border border-neutral-200 bg-white flex items-center justify-center text-neutral-600">{icon}</div>
      <h3 className="text-lg font-bold tracking-tight">{title}</h3>
      <p className="text-xs text-neutral-500 font-light leading-relaxed">{description}</p>
    </div>
  );
}

function formatDate(value: string): string {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}
