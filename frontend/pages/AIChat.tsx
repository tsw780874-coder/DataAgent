import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Database,
  FileText,
  Globe2,
  Loader2,
  Play,
  RefreshCw,
  Send,
  Workflow,
} from 'lucide-react';
import { agentApi, AgentTaskEvent, AgentTaskResult, AgentTaskStatus } from '../api/agentApi';
import { ApiError, formatApiErrorDetail } from '../api/apiClient';
import { BackendChatMessage, BackendChatSession, chatApi } from '../api/chatApi';
import { BackendDataSource, datasourceApi } from '../api/datasourceApi';
import { OnlineSearchConfig, onlineSearchApi } from '../api/onlineSearchApi';
import {
  DataRequirementPlan,
  UniversalAnalysisResult,
  UniversalSqlPlan,
  universalAnalysisApi,
} from '../api/universalAnalysisApi';

type AnalysisMode = 'universal_workflow' | 'agent_runtime';

const CHAT_MESSAGE_CONTENT_LIMIT = 50000;
const CHAT_REPORT_SOFT_LIMIT = 46000;
const REPORT_CITATION_LIMIT = 15;
const REPORT_CHART_ROW_LIMIT = 8;
const REPORT_TEXT_FIELD_LIMIT = 500;
const REPORT_SECTION_BODY_LIMIT = 6000;

const statusLabels: Record<AgentTaskStatus, string> = {
  queued: '任务已创建',
  thinking: '理解问题',
  planning: '生成分析计划',
  schema_inspecting: '读取数据 Schema',
  semantic_resolving: '解析业务语义',
  sql_generating: '生成 SQL',
  sql_executing: '执行 SQL 查询',
  analyzing: '执行 Python 分析',
  chart_generating: '生成图表配置',
  report_generating: '生成分析报告',
  completed: '分析完成',
  failed: '分析失败',
};

function requiresOnlineSearch(plan?: DataRequirementPlan): boolean {
  return Boolean(plan?.required_sources.some((source) => ['web_search', 'news_search'].includes(source.source_type)));
}

function hasConfiguredProvider(config?: OnlineSearchConfig | null): boolean {
  // Always allow — backend falls back to external providers + RAG when no web search key is configured
  if (!config) return true;
  return Boolean(config.enabled || Object.values(config.configured_providers || {}).some(Boolean));
}

function formatEventList(events: AgentTaskEvent[]): string {
  if (!events.length) return '暂无事件。';
  return events.map((event) => `- ${statusLabels[event.event] || event.event} / ${event.node}`).join('\n');
}

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(2)}%`;
}

function buildRequirementMessage(mode: AnalysisMode, plan?: DataRequirementPlan, onlineConfig?: OnlineSearchConfig | null): string {
  if (!plan) {
    return `### 缺少真实数据源

${mode === 'agent_runtime' ? 'Agent Runtime' : 'Universal Workflow'} 需要真实数据源。前端不会生成离线模拟分析结论。`;
  }

  const sources = plan.required_sources
    .map((source) => `- ${source.source_type}：${source.purpose}${source.freshness_days ? `，时间范围 ${source.freshness_days} 天` : ''}`)
    .join('\n');
  const configured = Object.entries(onlineConfig?.configured_providers || {})
    .filter(([, ok]) => ok)
    .map(([name]) => name)
    .join('、') || '暂无';
  const onlineHint = requiresOnlineSearch(plan)
    ? `

### 在线搜索状态
- 启用：${onlineConfig?.enabled ? '是' : '否'}
- 可用 Provider：${configured}

如果已配置 Key 但这里显示未启用，请到“数据中心 → 在线搜索”勾选启用并保存。`
    : '';
  const notes = plan.notes.length ? `\n\n### 约束\n${plan.notes.map((note) => `- ${note}`).join('\n')}` : '';

  return `### 需要接入真实数据源

后端 Data Requirement Planner 已识别该问题的数据需求：

- Domain：${plan.domain_intent.domain}
- Intent：${plan.intent}
- Analysis Skills：${plan.analysis_skills.join('、') || 'trend'}
- Requires Citations：${plan.requires_citations ? '是' : '否'}

### 所需数据源
${sources || '- 暂无明确数据源需求'}

当前没有可执行的数据源。前端不会生成离线模拟结论。${onlineHint}${notes}`;
}

function buildAgentReportMarkdown(result: AgentTaskResult | null): string {
  if (!result) return '';
  const trend = result.analysis.trend;
  const sections = result.report.sections.map((section) => `### ${section.heading}\n${section.body}`).join('\n\n');
  return `## ${result.report.title}

${result.report.summary}

### 核心统计
- 查询行数：${result.row_count}
- 趋势方向：${trend.direction}
- 变化率：${formatPercent(trend.change_rate)}
- 起始值：${trend.first_value}
- 结束值：${trend.last_value}
- 异常点数量：${result.analysis.anomalies.length}

### SQL
\`\`\`sql
${result.sql}
\`\`\`

${sections}`;
}

function buildSqlPlanMarkdown(plan: UniversalSqlPlan): string {
  return `## SQL Plan 已生成，等待确认执行

- Audit ID：${plan.audit_id}
- Domain：${plan.domain_intent.domain}
- Intent：${plan.domain_intent.intent}
- Read Only：${plan.read_only ? '是' : '否'}
- Audit Allowed：${plan.audit.allowed ? '是' : '否'}

### 可审核 SQL
\`\`\`sql
${plan.sql_plan.sql}
\`\`\`

请检查 SQL Plan。确认无误后，点击右侧“确认执行 SQL Plan”。`;
}

function truncateText(value: unknown, maxLength = REPORT_TEXT_FIELD_LIMIT): string {
  const text = String(value ?? '');
  if (text.length <= maxLength) return text;
  return `${text.slice(0, maxLength)}...`;
}

function compactValue(value: unknown): unknown {
  if (typeof value === 'string') return truncateText(value);
  if (Array.isArray(value)) return value.slice(0, REPORT_CHART_ROW_LIMIT).map(compactValue);
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, item]) => [key, compactValue(item)]),
    );
  }
  return value;
}

function compactChartForChat(chart: Record<string, unknown>): Record<string, unknown> {
  const compact = { ...chart };
  if (Array.isArray(compact.data)) {
    const rows = compact.data as unknown[];
    compact.data = rows.slice(0, REPORT_CHART_ROW_LIMIT).map(compactValue);
    if (rows.length > REPORT_CHART_ROW_LIMIT) {
      compact.data_truncated_count = rows.length - REPORT_CHART_ROW_LIMIT;
    }
  }
  return compact;
}

function fitChatContent(markdown: string): string {
  if (markdown.length <= CHAT_MESSAGE_CONTENT_LIMIT) return markdown;
  return `${markdown.slice(0, CHAT_REPORT_SOFT_LIMIT)}

### 内容截断
报告正文过长，已保留核心结论、前 ${REPORT_CITATION_LIMIT} 条引用和图表预览。完整执行链路请查看 Trace / Report Center。`;
}

export function buildUniversalReportMarkdownV2(result: UniversalAnalysisResult): string {
  const analysis = result.analysis_results
    .map((item) => `### ${item.skill_name}\n\`\`\`json\n${JSON.stringify(compactValue(item.summary), null, 2)}\n\`\`\``)
    .join('\n\n');
  const trace = result.trace.steps.map((step, index) => `${index + 1}. ${step.name} / ${step.status}`).join('\n');
  const sections = result.report.sections
    .map((section) => `### ${section.heading}\n${truncateText(section.body, REPORT_SECTION_BODY_LIMIT)}`)
    .join('\n\n');
  const citations = (result.citations || [])
    .slice(0, REPORT_CITATION_LIMIT)
    .map((item, index) => `${index + 1}. [${item.title}](${item.url}) / ${item.source}${item.published_at ? ` / ${item.published_at}` : ''}`)
    .join('\n');
  const retrievalSources = Object.values(result.retrieval_summary?.sources || {})
    .map((source) => {
      const score = typeof source.score === 'number' ? ` / score=${(source.score * 100).toFixed(0)}%` : '';
      const credibility = typeof source.credibility === 'number' ? ` / credibility=${(source.credibility * 100).toFixed(0)}%` : '';
      const freshness = typeof source.freshness === 'number' ? ` / freshness=${(source.freshness * 100).toFixed(0)}%` : '';
      return `- ${source.source_id} / level=${source.level || 'unknown'} / provider=${source.provider || 'unknown'} / rows=${source.row_count ?? 0}${score}${credibility}${freshness}`;
    })
    .join('\n');
  const retrievalFailures = (result.retrieval_summary?.failures || [])
    .map((failure) => `- ${failure.source_id} / ${failure.level}: ${failure.error}`)
    .join('\n');
  const retrievalSummary = result.retrieval_summary
    ? `### Hybrid Retrieval
- status=${result.retrieval_summary.status}
- confidence=${formatPercent(result.retrieval_summary.confidence || 0)}

${retrievalSources ? `#### Sources\n${retrievalSources}\n` : ''}
${retrievalFailures ? `#### Degraded Sources\n${retrievalFailures}\n` : ''}`
    : '';

  const citationFooter = (result.citations || []).length > REPORT_CITATION_LIMIT
    ? `\n\n已显示前 ${REPORT_CITATION_LIMIT} 条引用，共 ${(result.citations || []).length} 条。`
    : '';

  return fitChatContent(`## ${result.report.title}

${truncateText(result.report.summary, 3000)}

### Universal Workflow
- domain=${result.domain_intent.domain}
- intent=${result.domain_intent.intent}
- template=${result.workflow_template.template_name}
- data_source=${result.selected_data_source.source_id}
- connector=${result.selected_data_source.connector_type}
- row_count=${result.data.row_count}

${retrievalSummary}

### Query
\`\`\`
${result.data.query}
\`\`\`

${analysis}

### Chart Config
\`\`\`json
${JSON.stringify(compactChartForChat(result.chart), null, 2)}
\`\`\`

${citations ? `### Citations\n${citations}${citationFooter}\n` : ''}

### Trace
${trace}

${sections}`);
}

export const AIChat: React.FC = () => {
  const [sessions, setSessions] = useState<BackendChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState('');
  const [messages, setMessages] = useState<BackendChatMessage[]>([]);
  const [promptInput, setPromptInput] = useState('');
  const [analysisMode, setAnalysisMode] = useState<AnalysisMode>('universal_workflow');
  const [dataSources, setDataSources] = useState<BackendDataSource[]>([]);
  const [datasourceId, setDatasourceId] = useState('');
  const [onlineSearchConfig, setOnlineSearchConfig] = useState<OnlineSearchConfig | null>(null);
  const [pendingSqlPlan, setPendingSqlPlan] = useState<UniversalSqlPlan | null>(null);
  const [lastEvents, setLastEvents] = useState<AgentTaskEvent[]>([]);
  const [statusMessage, setStatusMessage] = useState('');
  const [streamProgress, setStreamProgress] = useState<{ event: string; message: string } | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const activeSession = useMemo(() => sessions.find((session) => session.id === activeSessionId) || null, [sessions, activeSessionId]);
  const selectedDataSource = dataSources.find((source) => source.id === datasourceId) || null;

  useEffect(() => {
    void bootstrap();
  }, []);

  useEffect(() => {
    if (!activeSessionId) return;
    void loadMessages(activeSessionId);
  }, [activeSessionId]);

  const bootstrap = async () => {
    setError('');
    try {
      const [loadedSessions, sources, onlineConfig] = await Promise.all([
        chatApi.listSessions(),
        datasourceApi.list(),
        onlineSearchApi.getConfig(),
      ]);
      setSessions(loadedSessions);
      setActiveSessionId(loadedSessions[0]?.id || '');
      setDataSources(sources);
      setDatasourceId(sources[0]?.id || '');
      setOnlineSearchConfig(onlineConfig);
    } catch (err) {
      console.error('AIChat bootstrap failed:', err);
      if (err instanceof TypeError && err.message === 'Failed to fetch') {
        setError('无法连接到后端服务。请确认 FastAPI 后端已在端口 8000 启动。\n\n启动命令：cd backend && uv run uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000');
      } else if (err instanceof ApiError && err.status === 401) {
        setError('登录已过期，请重新登录。');
      } else {
        const message = err instanceof Error ? err.message : String(err);
        setError(`无法读取历史会话或数据源：${message}`);
      }
    }
  };

  const loadMessages = async (sessionId: string) => {
    try {
      setMessages(await chatApi.listMessages(sessionId));
    } catch (err) {
      console.error('Load chat messages failed:', err);
      setError('无法读取该历史会话。');
    }
  };

  const refreshSessions = async (sessionId?: string) => {
    const loaded = await chatApi.listSessions();
    setSessions(loaded);
    if (sessionId) setActiveSessionId(sessionId);
  };

  const createNewChat = async () => {
    setError('');
    setPendingSqlPlan(null);
    setLastEvents([]);
    try {
      const session = await chatApi.createSession({ title: '新的数据分析', mode: analysisMode, datasource_id: datasourceId || null });
      await refreshSessions(session.id);
      setMessages([]);
    } catch (err) {
      console.error('Create chat session failed:', err);
      setError('创建历史会话失败。');
    }
  };

  const ensureSession = async (question: string): Promise<BackendChatSession> => {
    if (activeSession) return activeSession;
    const session = await chatApi.createSession({
      title: shortTitle(question),
      mode: analysisMode,
      datasource_id: datasourceId || null,
    });
    await refreshSessions(session.id);
    return session;
  };

  const saveAssistantMessage = async (sessionId: string, content: string, modelUsed: string, metadata: Record<string, unknown> = {}) => {
    const saved = await chatApi.addMessage(sessionId, {
      role: 'assistant',
      content,
      model_used: modelUsed,
      metadata,
    });
    setMessages((current) => [...current, saved]);
    await refreshSessions(sessionId);
  };

  const handleSendMessage = async () => {
    if (!promptInput.trim() || busy) return;
    const question = promptInput.trim();
    setPromptInput('');
    setBusy(true);
    setError('');
    setStatusMessage('正在保存用户消息并启动后端分析...');
    setPendingSqlPlan(null);

    try {
      const session = await ensureSession(question);
      if (messages.length === 0 && session.title === '新的数据分析') {
        await chatApi.updateSession(session.id, { title: shortTitle(question), mode: analysisMode, datasource_id: datasourceId || null });
      }
      const userMessage = await chatApi.addMessage(session.id, { role: 'user', content: question, metadata: { mode: analysisMode } });
      setMessages((current) => [...current, userMessage]);

      if (analysisMode === 'agent_runtime') {
        await runAgentRuntime(session.id, question);
      } else {
        await runUniversalWorkflow(session.id, question);
      }
      await refreshSessions(session.id);
    } catch (err) {
      console.error('Send message failed:', err);
      if (err instanceof TypeError && err.message === 'Failed to fetch') {
        setError('无法连接到后端服务。请确认 FastAPI 后端已在端口 8000 启动。\n\n启动命令：cd backend && uv run uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000');
      } else if (err instanceof ApiError) {
        const detail = formatApiErrorDetail(err.payload, err.message);
        if (err.status === 501) {
          setError(`分析功能暂不可用：${detail}`);
        } else {
          setError(`后端返回错误 (${err.status})：${detail}`);
        }
      } else {
        const message = err instanceof Error ? err.message : String(err);
        setError(`分析失败：${message}`);
      }
    } finally {
      setBusy(false);
      setStatusMessage('');
    }
  };

  const runUniversalWorkflow = async (sessionId: string, question: string) => {
    setStatusMessage('正在判断数据需求...');
    const [plan, onlineConfig] = await Promise.all([
      universalAnalysisApi.planDataRequirements(question),
      onlineSearchApi.getConfig(),
    ]);
    setOnlineSearchConfig(onlineConfig);

    if (requiresOnlineSearch(plan)) {
      if (!hasConfiguredProvider(onlineConfig)) {
        await saveAssistantMessage(sessionId, buildRequirementMessage(analysisMode, plan, onlineConfig), 'Universal Workflow', { status: 'missing_data_source' });
        return;
      }
      setStatusMessage('正在执行在线搜索分析...');
      setStreamProgress(null);
      const result = await new Promise<any>((resolve, reject) => {
        const controller = universalAnalysisApi.runStream(
          { question, allow_online_search: true, limit: 10 },
          (event, data: any) => {
            if (event === 'domain_routed') {
              setStreamProgress({ event, message: `领域路由: ${data.domain}` });
            } else if (event === 'data_retrieved') {
              setStreamProgress({ event, message: `数据检索中... ${data.connector_type || ''}` });
            } else if (event === 'analysis_complete') {
              setStreamProgress({ event, message: `分析完成 — ${data.row_count || 0} 行数据` });
            } else if (event === 'result') {
              setStreamProgress({ event, message: '报告生成完毕' });
              resolve(data);
            } else if (event === 'error') {
              reject(new Error(data.message || '分析失败'));
            }
          },
          (err) => reject(err),
        );
        return () => controller.abort();
      });
      setStreamProgress(null);
      await saveAssistantMessage(sessionId, buildUniversalReportMarkdownV2(result), 'Universal Online Search', { status: 'completed', domain: result.domain_intent?.domain || result.question });
      return;
    }

    if (!datasourceId) {
      await saveAssistantMessage(sessionId, buildRequirementMessage(analysisMode, plan, onlineConfig), 'Universal Workflow', { status: 'missing_data_source' });
      return;
    }

    setStatusMessage('正在生成可审核 SQL Plan...');
    const sqlPlan = await universalAnalysisApi.createSqlPlan({ question, datasource_id: datasourceId });
    setPendingSqlPlan(sqlPlan);
    await saveAssistantMessage(sessionId, buildSqlPlanMarkdown(sqlPlan), 'Universal SQL Plan', { audit_id: sqlPlan.audit_id });
  };

  const executePendingSqlPlan = async () => {
    if (!pendingSqlPlan || !activeSessionId || busy) return;
    setBusy(true);
    setError('');
    setStatusMessage('正在执行已审核 SQL Plan...');
    try {
      const result = await universalAnalysisApi.run(pendingSqlPlan.execution_request);
      setPendingSqlPlan(null);
      await saveAssistantMessage(activeSessionId, buildUniversalReportMarkdownV2(result), 'Universal Workflow', { status: 'completed', audit_id: pendingSqlPlan.audit_id });
    } catch (err) {
      console.error('Execute SQL plan failed:', err);
      const detail = err instanceof ApiError
        ? formatApiErrorDetail(err.payload, err.message)
        : (err instanceof Error ? err.message : String(err));
      setError(`SQL Plan 执行失败：${detail}`);
    } finally {
      setBusy(false);
      setStatusMessage('');
    }
  };

  const runAgentRuntime = async (sessionId: string, question: string) => {
    if (!datasourceId) {
      await saveAssistantMessage(sessionId, buildRequirementMessage('agent_runtime'), 'Agent Runtime', { status: 'missing_data_source' });
      return;
    }
    setStatusMessage('正在创建 Agent Runtime 任务...');
    const task = await agentApi.createTask({ question, datasource_id: datasourceId, domain: 'enterprise_operations' });
    const events = await agentApi.getTaskEvents(task.id);
    setLastEvents(events);
    const latestTask = task.status === 'completed' || task.status === 'failed' ? task : await agentApi.getTask(task.id);
    const content = latestTask.status === 'completed'
      ? `任务 ID：\`${latestTask.id}\`

数据源：${selectedDataSource?.name || latestTask.datasource_id || '未指定'}

### Agent Runtime 执行过程
${formatEventList(events)}

${buildAgentReportMarkdown(latestTask.result)}`
      : `任务 ID：\`${latestTask.id}\`

### Agent Runtime 执行过程
${formatEventList(events)}

### 分析未完成
${latestTask.error || '后端 Agent 任务未返回完成结果。'}`;
    await saveAssistantMessage(sessionId, content, 'Agent Runtime', { task_id: latestTask.id, status: latestTask.status });
  };

  const copyDatasourceId = async () => {
    if (!datasourceId) return;
    await navigator.clipboard.writeText(datasourceId);
  };

  return (
    <div className="h-[calc(100vh-3.5rem)] flex bg-white font-sans overflow-hidden text-black selection:bg-black selection:text-white">
      <div className="w-64 border-r border-neutral-200 bg-white p-4 flex flex-col justify-between shrink-0">
        <div>
          <button onClick={() => void createNewChat()} className="w-full py-2.5 border border-black text-xs uppercase tracking-[0.2em] font-mono hover:bg-black hover:text-white transition-colors flex items-center justify-center space-x-2 mb-6">
            <Play size={14} />
            <span>新建分析</span>
          </button>
          <div className="text-[10px] uppercase font-mono tracking-widest text-neutral-400 mb-3 px-1">历史会话</div>
          <div className="border border-emerald-200 bg-emerald-50 text-emerald-800 p-3 text-[11px] font-light leading-relaxed mb-4">
            会话、消息、任务、报告和 Trace 均来自后端，不再依赖前端本地状态。
          </div>
          <div className="space-y-1 overflow-y-auto max-h-[calc(100vh-18rem)] pr-1">
            {sessions.length === 0 ? (
              <div className="text-xs text-neutral-400 border border-dashed border-neutral-200 p-3">暂无历史会话</div>
            ) : sessions.map((session) => {
              const isActive = session.id === activeSessionId;
              return (
                <button key={session.id} onClick={() => setActiveSessionId(session.id)} className={`w-full p-2.5 text-left text-xs transition-all ${isActive ? 'bg-neutral-100 font-medium text-black border border-neutral-300' : 'text-neutral-600 hover:text-black hover:bg-neutral-50'}`}>
                  <p className="truncate tracking-tight">{session.title}</p>
                  <p className="text-[10px] font-mono text-neutral-400 mt-0.5">{session.messages_count} messages / {formatDate(session.updated_at)}</p>
                </button>
              );
            })}
          </div>
        </div>
        <div className="pt-4 border-t border-neutral-100 text-[10px] font-mono text-neutral-400 space-y-1">
          <div>REAL DATA ONLY</div>
          <div>不生成离线模拟分析结论</div>
        </div>
      </div>

      <div className="flex-1 flex flex-col relative bg-white border-r border-neutral-200">
        <div className="h-14 border-b border-neutral-200 flex items-center justify-between px-8 bg-white/90 backdrop-blur-sm z-10">
          <div className="flex items-center space-x-3">
            <span className="text-xs uppercase font-mono tracking-widest font-semibold text-black bg-neutral-100 border border-neutral-300 px-2.5 py-1">数据分析工作区</span>
            <span className="text-[11px] font-mono text-neutral-400 hidden sm:inline">提问 → 真实数据获取 → 分析 → 图表 → 报告</span>
          </div>
          <span className="text-[10px] font-mono text-neutral-400">Mode: {analysisMode === 'agent_runtime' ? 'Agent Runtime' : 'Universal Workflow'}</span>
        </div>

        <div className="flex-1 overflow-y-auto p-8 md:p-14 space-y-12">
          {error && <StatusBox tone="error" icon={<AlertTriangle size={14} />} message={error} />}
          {statusMessage && <StatusBox tone="success" icon={<Loader2 size={14} className="animate-spin" />} message={statusMessage} />}
          {streamProgress && analysisMode === 'universal_workflow' && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-xs text-blue-800 space-y-1">
              <div className="flex items-center gap-2 font-semibold">
                <Loader2 size={12} className="animate-spin" />
                检索进度
              </div>
              <div className="pl-5">{streamProgress.message}</div>
            </div>
          )}

          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto py-20 space-y-6">
              <span className="text-xs font-mono uppercase tracking-[0.3em] text-neutral-400">UNIVERSAL DATA ANALYST AGENT</span>
              <h2 className="text-3xl font-light tracking-tighter text-black">输入真实业务问题，启动数据分析闭环。</h2>
              <p className="text-xs text-neutral-500 font-light leading-relaxed">
                有结构化数据源时会生成可审核 SQL Plan；热点、新闻、游戏热度等实时问题会自动判断是否可走在线搜索 Provider。
              </p>
            </div>
          ) : (
            <div className="max-w-3xl mx-auto space-y-12">
              {messages.map((msg) => (
                <div key={msg.id} className="space-y-3 border-b border-neutral-100 pb-10">
                  <div className="flex items-center justify-between text-xs font-mono uppercase tracking-widest text-neutral-400">
                    <span className={`font-bold ${msg.role === 'user' ? 'text-neutral-500' : 'text-black'}`}>[{msg.role === 'user' ? '用户问题' : 'Agent 回复'}]</span>
                    <span>{formatDate(msg.created_at)} {msg.model_used ? `// ${msg.model_used}` : ''}</span>
                  </div>
                  {msg.role === 'user' ? (
                    <div className="text-lg md:text-xl font-light leading-relaxed italic text-neutral-800 border-l-2 border-black pl-4 my-4">{msg.content}</div>
                  ) : (
                    <div className="text-sm md:text-base leading-relaxed text-black font-light space-y-4 whitespace-pre-wrap">{msg.content}</div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="p-6 border-t border-neutral-200 bg-white">
          <div className="max-w-3xl mx-auto space-y-3">
            <div className="relative">
              <textarea
                value={promptInput}
                onChange={(event) => setPromptInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault();
                    void handleSendMessage();
                  }
                }}
                placeholder="输入真实数据分析问题，例如：当前最火的游戏"
                rows={3}
                className="w-full bg-neutral-50 border border-neutral-200 p-4 text-sm text-black focus:outline-none focus:border-black resize-none font-light placeholder:text-neutral-400"
              />
              <button onClick={() => void handleSendMessage()} disabled={!promptInput.trim() || busy} className="absolute right-3 bottom-3 bg-black text-white px-4 py-2 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30 disabled:hover:bg-black transition-colors flex items-center space-x-2">
                <span>{analysisMode === 'universal_workflow' ? '运行工作流' : '运行分析'}</span>
                <Send size={12} />
              </button>
            </div>
            <div className="flex justify-between items-center text-[10px] font-mono text-neutral-400">
              <span>Enter 执行 // Shift+Enter 换行</span>
              <span>结果必须来自后端与真实数据源</span>
            </div>
          </div>
        </div>
      </div>

      <div className="w-80 border-l border-neutral-200 bg-white p-6 space-y-8 overflow-y-auto shrink-0">
        <PanelHeader title="分析模式" />
        <div className="grid grid-cols-1 gap-2">
          <ModeButton active={analysisMode === 'universal_workflow'} title="Universal Workflow" description="结构化数据走 SQL Plan；实时问题走在线搜索。" onClick={() => setAnalysisMode('universal_workflow')} />
          <ModeButton active={analysisMode === 'agent_runtime'} title="Agent Runtime" description="走 /agent/tasks，保留 Agent 任务事件。" onClick={() => setAnalysisMode('agent_runtime')} />
        </div>

        <div className="space-y-3">
          <PanelHeader title="真实数据源" icon={<Database size={14} />} />
          <select value={datasourceId} onChange={(event) => setDatasourceId(event.target.value)} className="w-full bg-neutral-50 border border-neutral-200 p-2.5 text-xs font-mono focus:outline-none focus:border-black" disabled={dataSources.length === 0}>
            {dataSources.length === 0 ? <option value="">无结构化数据源</option> : dataSources.map((source) => <option key={source.id} value={source.id}>{source.name} / {source.type}</option>)}
          </select>
          {selectedDataSource ? (
            <div className="border border-neutral-200 bg-white p-3 space-y-2">
              <div className="text-xs font-bold text-black">{selectedDataSource.name}</div>
              <div className="text-[10px] font-mono text-neutral-500 break-all">{selectedDataSource.id}</div>
              <button onClick={() => void copyDatasourceId()} className="text-[10px] font-mono text-neutral-500 hover:text-black flex items-center gap-1">
                <Copy size={11} />
                复制 datasource_id
              </button>
            </div>
          ) : (
            <div className="border border-dashed border-neutral-300 bg-neutral-50 p-3 text-xs text-neutral-500 font-light leading-relaxed">
              无结构化数据源时，实时热点问题会优先尝试在线搜索；其他问题会提示缺少真实数据源。
            </div>
          )}
        </div>

        <div className="space-y-3">
          <PanelHeader title="在线搜索" icon={<Globe2 size={14} />} />
          <div className="border border-neutral-200 bg-neutral-50 p-3 text-xs text-neutral-600 font-light leading-relaxed space-y-2">
            <MiniLine label="Enabled" value={onlineSearchConfig?.enabled ? 'yes' : 'no'} />
            <MiniLine label="Provider" value={onlineSearchConfig?.provider || 'unknown'} />
            <MiniLine
              label="Configured"
              value={Object.entries(onlineSearchConfig?.configured_providers || {}).filter(([, ok]) => ok).map(([name]) => name).join('、') || 'none'}
            />
          </div>
          <button onClick={() => void bootstrap()} className="text-[10px] font-mono text-neutral-400 hover:text-black flex items-center gap-1">
            <RefreshCw size={11} />
            刷新配置
          </button>
        </div>

        {pendingSqlPlan && (
          <div className="space-y-4 border border-neutral-200 p-4 bg-neutral-50">
            <PanelHeader title="SQL Plan 待确认" icon={<FileText size={14} />} />
            <div className="text-[10px] font-mono text-neutral-500 break-all">Audit：{pendingSqlPlan.audit_id}</div>
            <button onClick={() => void executePendingSqlPlan()} disabled={busy || !pendingSqlPlan.audit.allowed} className="w-full bg-black text-white px-4 py-2 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30">
              确认执行 SQL Plan
            </button>
          </div>
        )}

        {lastEvents.length > 0 && (
          <div className="space-y-3">
            <PanelHeader title="Agent Events" icon={<Workflow size={14} />} />
            <div className="space-y-2">
              {lastEvents.map((event) => (
                <div key={event.id} className="border border-neutral-200 p-2 text-[10px] font-mono text-neutral-600">
                  {statusLabels[event.event] || event.event} / {event.node}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

function PanelHeader({ title, icon }: { title: string; icon?: React.ReactNode }) {
  return <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-widest text-neutral-400">{icon}{title}</div>;
}

function ModeButton({ active, title, description, onClick }: { active: boolean; title: string; description: string; onClick: () => void }) {
  return (
    <button onClick={onClick} className={`text-left border p-3 transition-all ${active ? 'border-black bg-neutral-50' : 'border-neutral-200 hover:border-neutral-400'}`}>
      <div className="text-xs font-bold">{title}</div>
      <div className="text-[11px] text-neutral-500 font-light mt-1 leading-relaxed">{description}</div>
    </button>
  );
}

function MiniLine({ label, value }: { label: string; value: string }) {
  return <div className="flex justify-between gap-3"><span className="font-mono text-neutral-400">{label}</span><span className="text-black text-right break-all">{value}</span></div>;
}

function StatusBox({ tone, icon, message }: { tone: 'error' | 'success'; icon: React.ReactNode; message: string }) {
  const className = tone === 'error' ? 'border-red-200 bg-red-50 text-red-700' : 'border-emerald-200 bg-emerald-50 text-emerald-700';
  return <div className={`p-4 border text-xs font-light flex gap-2 ${className}`}>{icon}<span>{message}</span></div>;
}

function shortTitle(value: string): string {
  return value.length > 28 ? `${value.slice(0, 28)}...` : value;
}

function formatDate(value: string): string {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}
