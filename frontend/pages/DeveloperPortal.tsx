import React, { useState } from 'react';
import {
  BookOpen,
  Copy,
  Database,
  FileText,
  MessageSquare,
  Route,
  Terminal
} from 'lucide-react';

type ApiDocTab = 'auth' | 'data' | 'agent' | 'models';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const DeveloperPortal: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ApiDocTab>('agent');
  const [copied, setCopied] = useState<string | null>(null);

  const copySnippet = async (key: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopied(key);
    setTimeout(() => setCopied(null), 1800);
  };

  const authSnippet = `curl -X POST ${API_BASE}/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{
    "usernameOrEmail": "your_username_or_email",
    "password": "your_password"
  }'`;

  const dataSnippet = `curl -X POST ${API_BASE}/datasources \\
  -H "Authorization: Bearer $DATAAGENT_ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "name": "Enterprise SQLite",
    "type": "sqlite",
    "config": {
      "database_path": "C:/path/to/enterprise.sqlite3"
    }
  }'`;

  const agentSnippet = `curl -X POST ${API_BASE}/agent/tasks \\
  -H "Authorization: Bearer $DATAAGENT_ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "question": "分析今年销售下降原因",
    "datasource_id": "ds_xxx",
    "domain": "enterprise_operations"
  }'`;

  const modelSnippet = `curl ${API_BASE}/models/health \\
  -H "Authorization: Bearer $DATAAGENT_ACCESS_TOKEN"

curl -X POST ${API_BASE}/models/test \\
  -H "Authorization: Bearer $DATAAGENT_ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "deepseek-v4-flash",
    "prompt": "用中文回复：pong",
    "timeout_seconds": 10
  }'`;

  const snippets: Record<ApiDocTab, string> = {
    auth: authSnippet,
    data: dataSnippet,
    agent: agentSnippet,
    models: modelSnippet,
  };

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">REAL API DOCUMENTATION</span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">开发者接口</h1>
          <p className="text-xs text-neutral-500 font-light mt-1 max-w-2xl">
            当前页面只保留 DataAgent 已实现的真实后端接口说明。不展示虚构 SDK、虚构域名、假论坛或未落地的 Agent 发布能力。
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-px bg-neutral-100 border border-neutral-100">
        {[
          ['认证', '/auth/login /auth/me', BookOpen],
          ['数据源', '/datasources', Database],
          ['Agent 分析', '/agent/tasks /trace', MessageSquare],
          ['模型网关', '/models', Route],
        ].map(([title, desc, Icon]) => (
          <div key={title as string} className="bg-white p-6">
            <Icon size={18} className="text-neutral-500" />
            <h3 className="text-sm font-bold mt-4">{title as string}</h3>
            <p className="text-[10px] font-mono text-neutral-400 mt-1">{desc as string}</p>
          </div>
        ))}
      </div>

      <div className="flex border-b border-neutral-200 space-x-8 text-xs font-mono overflow-x-auto">
        {[
          { id: 'agent', label: 'Agent 分析', icon: <MessageSquare size={14} /> },
          { id: 'data', label: '数据源', icon: <Database size={14} /> },
          { id: 'models', label: '模型网关', icon: <Terminal size={14} /> },
          { id: 'auth', label: '认证', icon: <BookOpen size={14} /> },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as ApiDocTab)}
            className={`flex items-center space-x-2 py-3 border-b-2 transition-all whitespace-nowrap ${
              activeTab === tab.id ? 'border-black text-black font-bold' : 'border-transparent text-neutral-400 hover:text-black'
            }`}
          >
            {tab.icon}
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 border border-neutral-200 bg-neutral-950 text-neutral-100 p-5 font-mono text-xs">
          <div className="flex justify-between items-center border-b border-neutral-800 pb-3 mb-4">
            <span className="text-neutral-400">cURL / 当前真实接口</span>
            <button
              onClick={() => copySnippet(activeTab, snippets[activeTab])}
              className="hover:text-white flex items-center gap-1"
            >
              <Copy size={12} />
              <span>{copied === activeTab ? '已复制' : '复制'}</span>
            </button>
          </div>
          <pre className="text-[11px] leading-relaxed overflow-x-auto whitespace-pre-wrap">{snippets[activeTab]}</pre>
        </div>

        <div className="border border-neutral-200 bg-white p-6 space-y-5">
          <div>
            <h3 className="text-sm font-bold">真实接口清单</h3>
            <p className="text-xs text-neutral-500 font-light mt-1">
              这些接口已在当前后端路由中存在，前端页面正在逐步对齐它们。
            </p>
          </div>
          <div className="space-y-2 text-xs font-mono">
            {[
              'POST /auth/register',
              'POST /auth/login',
              'GET /auth/me',
              'GET /datasources',
              'POST /datasources',
              'GET /datasources/{id}/schema',
              'GET /datasources/{id}/sample',
              'POST /agent/tasks',
              'GET /agent/tasks/{id}/events',
              'GET /reports',
              'GET /trace/{task_id}',
              'GET /models',
              'GET /models/routes',
              'GET /models/health',
              'POST /models/test',
            ].map((endpoint) => (
              <div key={endpoint} className="border border-neutral-100 bg-neutral-50 p-2">{endpoint}</div>
            ))}
          </div>
        </div>
      </div>

      <div className="border border-dashed border-neutral-300 bg-neutral-50 p-6 flex gap-3">
        <FileText size={16} className="text-neutral-500 shrink-0 mt-0.5" />
        <p className="text-xs text-neutral-500 font-light leading-relaxed">
          SDK、插件市场、开发者论坛、Agent 发布审核等能力尚未实现，当前不会再用静态页面伪装。后续如果要做，可以作为独立阶段接入真实后端。
        </p>
      </div>
    </div>
  );
};
