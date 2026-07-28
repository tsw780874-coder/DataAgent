import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  Database,
  FileText,
  Layers,
  RefreshCw,
  Route,
  ShieldCheck,
  Wrench,
  X,
} from 'lucide-react';
import { agentApi, AgentTask } from '../api/agentApi';
import { BackendDataSource, datasourceApi } from '../api/datasourceApi';
import { BackendModelHealth, BackendModelInfo, BackendModelRoute, modelApi } from '../api/modelApi';
import { BackendReport, reportApi } from '../api/reportApi';
import { AgentTrace, traceApi } from '../api/traceApi';
import { SqlPlanAuditRecord, universalAnalysisApi } from '../api/universalAnalysisApi';

type AdminTab =
  | 'overview'
  | 'agents'
  | 'data'
  | 'reports'
  | 'observability'
  | 'models'
  | 'sql_audits'
  | 'planned';

function formatDate(value: string): string {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function taskStatusLabel(status: AgentTask['status']): string {
  const labels: Record<AgentTask['status'], string> = {
    queued: '排队中',
    thinking: '理解问题',
    planning: '规划中',
    schema_inspecting: '读取 Schema',
    semantic_resolving: '解析语义',
    sql_generating: '生成 SQL',
    sql_executing: '执行 SQL',
    analyzing: '分析中',
    chart_generating: '生成图表',
    report_generating: '生成报告',
    completed: '已完成',
    failed: '失败',
  };
  return labels[status] || status;
}

function auditStatusLabel(audit: SqlPlanAuditRecord['audit']): string {
  if (audit.allowed) return '通过';
  if (audit.read_only) return '需复核';
  return '已阻断';
}

export const AdminCenter: React.FC = () => {
  const [activeTab, setActiveTab] = useState<AdminTab>('overview');
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [dataSources, setDataSources] = useState<BackendDataSource[]>([]);
  const [reports, setReports] = useState<BackendReport[]>([]);
  const [models, setModels] = useState<BackendModelInfo[]>([]);
  const [routes, setRoutes] = useState<Record<string, BackendModelRoute>>({});
  const [modelHealth, setModelHealth] = useState<BackendModelHealth | null>(null);
  const [sqlAudits, setSqlAudits] = useState<SqlPlanAuditRecord[]>([]);
  const [selectedTrace, setSelectedTrace] = useState<AgentTrace | null>(null);
  const [selectedAudit, setSelectedAudit] = useState<SqlPlanAuditRecord | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isTraceLoading, setIsTraceLoading] = useState(false);
  const [isAuditLoading, setIsAuditLoading] = useState(false);
  const [error, setError] = useState('');

  const completedTasks = tasks.filter((task) => task.status === 'completed').length;
  const failedTasks = tasks.filter((task) => task.status === 'failed').length;
  const runningTasks = tasks.filter((task) => !['completed', 'failed'].includes(task.status)).length;
  const allowedAudits = sqlAudits.filter((item) => item.audit.allowed).length;
  const blockedAudits = sqlAudits.filter((item) => !item.audit.allowed).length;
  const sensitiveAudits = sqlAudits.filter((item) => item.audit.sensitive_columns.length > 0).length;

  const latestTask = tasks[0] || null;
  const latestReport = reports[0] || null;

  const statusCards = useMemo(
    () => [
      ['Agent Tasks', tasks.length, `${completedTasks} completed / ${failedTasks} failed`, Bot],
      ['Data Sources', dataSources.length, '真实 DataSource API', Database],
      ['Reports', reports.length, latestReport ? latestReport.title : '暂无报告', FileText],
      ['Models', modelHealth?.configured_models ?? 0, modelHealth?.status || 'unknown', Layers],
      ['SQL Audits', sqlAudits.length, `${allowedAudits} 通过 / ${blockedAudits} 阻断`, ShieldCheck],
    ],
    [
      allowedAudits,
      blockedAudits,
      completedTasks,
      dataSources.length,
      failedTasks,
      latestReport,
      modelHealth,
      reports.length,
      sqlAudits.length,
      tasks.length,
    ]
  );

  const loadAdminData = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [
        taskResponse,
        datasourceResponse,
        reportResponse,
        modelResponse,
        routeResponse,
        healthResponse,
        auditResponse,
      ] = await Promise.all([
        agentApi.listTasks(),
        datasourceApi.list(),
        reportApi.list(),
        modelApi.list(),
        modelApi.routes(),
        modelApi.health(),
        universalAnalysisApi.listSqlAudits(),
      ]);
      setTasks(taskResponse);
      setDataSources(datasourceResponse);
      setReports(reportResponse);
      setModels(modelResponse);
      setRoutes(routeResponse);
      setModelHealth(healthResponse);
      setSqlAudits(auditResponse);
    } catch (err) {
      console.error('Load admin console failed:', err);
      setError('无法读取管理员控制台数据。请确认当前账号为 ADMIN，且后端服务已启动。');
    } finally {
      setIsLoading(false);
    }
  };

  const openTrace = async (taskId: string) => {
    setIsTraceLoading(true);
    setError('');
    try {
      setSelectedTrace(await traceApi.get(taskId));
    } catch (err) {
      console.error('Load admin trace failed:', err);
      setError('Trace 读取失败。请确认任务仍然存在，且当前账号拥有管理员权限。');
    } finally {
      setIsTraceLoading(false);
    }
  };

  const openAudit = async (auditId: string) => {
    setIsAuditLoading(true);
    setError('');
    try {
      setSelectedAudit(await universalAnalysisApi.getSqlAudit(auditId));
    } catch (err) {
      console.error('Load SQL audit failed:', err);
      setError('SQL 审计记录读取失败。请确认记录存在且当前账号有权限查看。');
    } finally {
      setIsAuditLoading(false);
    }
  };

  useEffect(() => {
    void loadAdminData();
  }, []);

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">
            AI PLATFORM CONSOLE // REAL BACKEND DATA
          </span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">管理员控制台</h1>
          <p className="text-xs text-neutral-500 font-light mt-1 max-w-2xl">
            管理员视图读取真实 AgentTask、DataSource、Report、Trace、Model Gateway 与 SQL Plan 审计记录。
          </p>
        </div>

        <button
          onClick={loadAdminData}
          disabled={isLoading}
          className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-40 flex items-center gap-2"
        >
          <RefreshCw size={13} className={isLoading ? 'animate-spin' : ''} />
          刷新控制台
        </button>
      </div>

      {error && (
        <div className="border border-red-200 bg-red-50 text-red-700 p-4 text-xs font-light flex gap-2">
          <AlertTriangle size={14} />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-8 gap-2 text-xs font-mono">
        {[
          { id: 'overview', label: '总览', icon: <BarChart3 size={15} /> },
          { id: 'agents', label: 'Agent', icon: <Bot size={15} /> },
          { id: 'data', label: 'Data', icon: <Database size={15} /> },
          { id: 'reports', label: 'Reports', icon: <FileText size={15} /> },
          { id: 'observability', label: 'Trace', icon: <Activity size={15} /> },
          { id: 'models', label: 'Models', icon: <Layers size={15} /> },
          { id: 'sql_audits', label: 'SQL 审计', icon: <ShieldCheck size={15} /> },
          { id: 'planned', label: '待接入', icon: <Wrench size={15} /> },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as AdminTab)}
            className={`p-3 border flex items-center justify-center gap-2 transition-colors ${
              activeTab === tab.id
                ? 'bg-black text-white border-black font-bold'
                : 'bg-white text-neutral-600 border-neutral-200 hover:border-black'
            }`}
          >
            {tab.icon}
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <div className="space-y-8">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-px bg-neutral-100 border border-neutral-100">
            {statusCards.map(([label, value, hint, Icon]) => (
              <div key={label as string} className="bg-white p-6">
                <div className="flex items-center justify-between text-neutral-400">
                  <span className="text-[10px] font-mono uppercase tracking-widest">{label as string}</span>
                  <Icon size={16} />
                </div>
                <div className="text-4xl font-light font-mono mt-5">{value as number}</div>
                <div className="text-[10px] font-mono text-neutral-400 mt-3 truncate">{hint as string}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="border border-neutral-200 bg-white p-6">
              <h3 className="text-sm font-bold mb-4">最近 Agent 任务</h3>
              {latestTask ? (
                <button
                  onClick={() => void openTrace(latestTask.id)}
                  className="w-full text-left border border-neutral-100 bg-neutral-50 p-4 hover:border-black"
                >
                  <div className="text-xs font-mono text-neutral-400">{latestTask.id}</div>
                  <div className="text-base font-bold mt-1">{latestTask.question}</div>
                  <div className="text-xs text-neutral-500 mt-2">
                    {taskStatusLabel(latestTask.status)} / {formatDate(latestTask.updated_at)}
                  </div>
                </button>
              ) : (
                <p className="text-xs text-neutral-500">暂无真实任务。</p>
              )}
            </div>

            <div className="border border-neutral-200 bg-white p-6">
              <h3 className="text-sm font-bold mb-4">模型网关健康</h3>
              <div className="text-3xl font-light font-mono">{modelHealth?.status === 'ok' ? 'OK' : 'DEGRADED'}</div>
              <p className="text-xs text-neutral-500 mt-3">
                已配置 {modelHealth?.configured_models ?? 0} / {modelHealth?.total_models ?? 0} 个模型。
                {(modelHealth?.missing_models.length ?? 0) > 0 && ` 缺失：${modelHealth?.missing_models.join(', ')}`}
              </p>
            </div>

            <div className="border border-neutral-200 bg-white p-6">
              <h3 className="text-sm font-bold mb-4">SQL Plan 审计</h3>
              <div className="grid grid-cols-3 gap-2 text-center font-mono">
                <div className="border border-neutral-100 bg-neutral-50 p-3">
                  <div className="text-2xl">{sqlAudits.length}</div>
                  <div className="text-[10px] text-neutral-400">总数</div>
                </div>
                <div className="border border-emerald-100 bg-emerald-50 p-3">
                  <div className="text-2xl text-emerald-700">{allowedAudits}</div>
                  <div className="text-[10px] text-emerald-700">通过</div>
                </div>
                <div className="border border-red-100 bg-red-50 p-3">
                  <div className="text-2xl text-red-700">{blockedAudits}</div>
                  <div className="text-[10px] text-red-700">阻断</div>
                </div>
              </div>
              <p className="text-xs text-neutral-500 mt-3">敏感字段命中：{sensitiveAudits} 条。</p>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'agents' && (
        <Panel title="Agent Runtime 任务视图" description="当前展示真实 AgentTask，避免使用本地展示型 Agent 数据。">
          <TaskTable tasks={tasks} onTrace={openTrace} />
        </Panel>
      )}

      {activeTab === 'data' && (
        <Panel title="数据源管理" description="读取真实 DataSource API。新增、测试、Schema 读取请在数据源页面执行。">
          {dataSources.length === 0 ? (
            <EmptyState text="暂无真实数据源。" />
          ) : (
            <div className="divide-y divide-neutral-100">
              {dataSources.map((source) => (
                <div key={source.id} className="py-4 flex flex-col md:flex-row md:items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-sm">{source.name}</div>
                    <div className="text-xs font-mono text-neutral-500">{source.id}</div>
                  </div>
                  <div className="text-xs font-mono text-neutral-600">
                    {source.type} / {formatDate(source.updated_at)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Panel>
      )}

      {activeTab === 'reports' && (
        <Panel title="报告中心管理视图" description="读取真实 Report API，报告由完成的 AgentTask 派生。">
          {reports.length === 0 ? (
            <EmptyState text="暂无真实报告。" />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {reports.map((report) => (
                <button
                  key={report.id}
                  onClick={() => void openTrace(report.task_id)}
                  className="border border-neutral-200 p-4 text-left hover:border-black"
                >
                  <div className="text-[10px] font-mono text-neutral-400">{report.id}</div>
                  <h4 className="font-bold text-sm mt-1">{report.title}</h4>
                  <p className="text-xs text-neutral-500 mt-2 line-clamp-2">{report.summary}</p>
                  <div className="text-[10px] font-mono text-neutral-400 mt-3">task: {report.task_id}</div>
                </button>
              ))}
            </div>
          )}
        </Panel>
      )}

      {activeTab === 'observability' && (
        <Panel title="Observability / Trace" description="选择任务查看真实持久化 Trace。这里不再展示临时本地日志。">
          <TaskTable tasks={tasks} onTrace={openTrace} />
        </Panel>
      )}

      {activeTab === 'models' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {models.map((model) => (
              <div key={model.id} className="border border-neutral-200 bg-white p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-[10px] font-mono text-neutral-400 uppercase">{model.provider}</div>
                    <h3 className="text-lg font-bold">{model.display_name}</h3>
                    <p className="text-xs font-mono text-neutral-500">{model.id}</p>
                  </div>
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 border ${
                      model.api_key_configured
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : 'bg-red-50 text-red-700 border-red-200'
                    }`}
                  >
                    {model.api_key_configured ? 'KEY 已配置' : 'KEY 缺失'}
                  </span>
                </div>
              </div>
            ))}
          </div>

          <Panel title="模型路由策略" description="读取真实 Model Gateway 路由配置。">
            <div className="space-y-3">
              {(Object.entries(routes) as Array<[string, BackendModelRoute]>).map(([taskType, route]) => (
                <div key={taskType} className="border border-neutral-100 bg-neutral-50 p-3 text-xs font-mono">
                  <span className="font-bold text-black">{taskType}</span>
                  <span className="text-neutral-500"> → {route.candidates.join(' → ')}</span>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {activeTab === 'sql_audits' && (
        <Panel
          title="SQL Plan 审计记录"
          description="读取真实 SQL Plan 审核记录。普通用户只能读取自己的记录，管理员可读取全部记录。"
        >
          <SqlAuditTable audits={sqlAudits} onOpen={openAudit} />
        </Panel>
      )}

      {activeTab === 'planned' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            ['Agent Registry', '尚未提供后端 Agent 注册、启停、版本发布 API。'],
            ['Workflow 管理', '当前有 Workflow 执行轨迹，但还没有可编辑 Workflow Definition API。'],
            ['Tool 管理', 'Tool Registry 是后端框架能力，前端管理 API 尚未开放。'],
            ['Knowledge 管理', '知识库 / RAG 管理 API 尚未生产化。'],
            ['Evaluation 控制台', '评测模块已有基础测试，但缺少可查询 Evaluation Run API。'],
            ['Security 策略', '权限已做路由级保护，但策略编辑、不可篡改审计日志仍待接入。'],
          ].map(([title, desc]) => (
            <div key={title} className="border border-dashed border-neutral-300 bg-neutral-50 p-5 flex gap-3">
              <Wrench size={15} className="text-neutral-500 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-sm font-bold">{title}</h3>
                <p className="text-xs text-neutral-500 font-light mt-1">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedTrace && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-neutral-200 max-w-4xl w-full p-8 space-y-6 shadow-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-neutral-200 pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">
                  TRACE / {selectedTrace.task_id}
                </span>
                <h2 className="text-2xl font-bold tracking-tight text-black mt-1">{selectedTrace.user_input}</h2>
              </div>
              <button onClick={() => setSelectedTrace(null)} className="text-neutral-400 hover:text-black">
                <X size={18} />
              </button>
            </div>
            {isTraceLoading ? (
              <p className="text-xs text-neutral-500 font-mono">正在读取 Trace...</p>
            ) : (
              <div className="space-y-5">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs font-mono">
                  <div className="border border-neutral-200 p-3">状态：{taskStatusLabel(selectedTrace.status)}</div>
                  <div className="border border-neutral-200 p-3">耗时：{selectedTrace.duration_ms}ms</div>
                  <div className="border border-neutral-200 p-3">事件：{selectedTrace.events.length}</div>
                  <div className="border border-neutral-200 p-3">工具：{selectedTrace.tool_calls.length}</div>
                </div>

                <div className="border border-neutral-200 p-4">
                  <h3 className="text-sm font-bold mb-3">Workflow 事件</h3>
                  <div className="space-y-2">
                    {selectedTrace.events.map((event) => (
                      <div key={event.id} className="grid grid-cols-1 md:grid-cols-[180px_180px_1fr] gap-2 text-xs font-mono">
                        <span className="text-neutral-400">{formatDate(event.created_at)}</span>
                        <span className="text-black">{event.node}</span>
                        <span className="text-neutral-600">{taskStatusLabel(event.event)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {selectedTrace.sql && (
                  <div className="border border-neutral-200 p-4">
                    <h3 className="text-sm font-bold mb-3">SQL</h3>
                    <pre className="bg-black text-white p-4 overflow-x-auto text-xs font-mono">{selectedTrace.sql}</pre>
                  </div>
                )}

                {selectedTrace.report && (
                  <div className="border border-neutral-200 bg-neutral-50 p-4">
                    <h3 className="font-bold">{selectedTrace.report.title}</h3>
                    <p className="text-sm text-neutral-600 font-light mt-2">{selectedTrace.report.summary}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {selectedAudit && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-neutral-200 max-w-4xl w-full p-8 space-y-6 shadow-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-neutral-200 pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">
                  SQL AUDIT / {selectedAudit.id}
                </span>
                <h2 className="text-2xl font-bold tracking-tight text-black mt-1">{selectedAudit.question}</h2>
              </div>
              <button onClick={() => setSelectedAudit(null)} className="text-neutral-400 hover:text-black">
                <X size={18} />
              </button>
            </div>

            {isAuditLoading ? (
              <p className="text-xs text-neutral-500 font-mono">正在读取 SQL 审计记录...</p>
            ) : (
              <div className="space-y-5">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs font-mono">
                  <div className="border border-neutral-200 p-3">状态：{auditStatusLabel(selectedAudit.audit)}</div>
                  <div className="border border-neutral-200 p-3">只读：{selectedAudit.audit.read_only ? '是' : '否'}</div>
                  <div className="border border-neutral-200 p-3">表：{selectedAudit.audit.tables.join(', ') || '-'}</div>
                  <div className="border border-neutral-200 p-3">字段：{selectedAudit.audit.columns.length}</div>
                </div>

                <SqlBlock title="原始 SQL" sql={selectedAudit.audit.original_sql} />
                <SqlBlock title="安全 SQL" sql={selectedAudit.audit.sanitized_sql} />

                {selectedAudit.audit.violations.length > 0 && (
                  <div className="border border-red-200 bg-red-50 p-4">
                    <h3 className="text-sm font-bold text-red-700 mb-3">风险命中</h3>
                    <ul className="space-y-1 text-xs text-red-700">
                      {selectedAudit.audit.violations.map((violation) => (
                        <li key={violation}>- {violation}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

function Panel({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div className="border border-neutral-200 bg-white p-6 space-y-5">
      <div>
        <h3 className="text-sm font-bold">{title}</h3>
        <p className="text-xs text-neutral-500 font-light mt-1">{description}</p>
      </div>
      {children}
    </div>
  );
}

function TaskTable({ tasks, onTrace }: { tasks: AgentTask[]; onTrace: (taskId: string) => Promise<void> }) {
  if (tasks.length === 0) return <EmptyState text="暂无真实 AgentTask。" />;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left font-mono text-xs">
        <thead>
          <tr className="border-b border-black text-[10px] uppercase tracking-[0.15em] text-neutral-400">
            <th className="pb-3 font-normal">问题</th>
            <th className="pb-3 font-normal">状态</th>
            <th className="pb-3 font-normal">数据源</th>
            <th className="pb-3 font-normal">更新时间</th>
            <th className="pb-3 font-normal text-right">Trace</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-neutral-100">
          {tasks.map((task) => (
            <tr key={task.id} className="hover:bg-neutral-50">
              <td className="py-4 pr-4">
                <div className="font-bold text-black text-sm">{task.question}</div>
                <div className="text-[10px] text-neutral-400 mt-1">{task.id}</div>
              </td>
              <td className="py-4 pr-4">{taskStatusLabel(task.status)}</td>
              <td className="py-4 pr-4 break-all">{task.datasource_id || '未指定'}</td>
              <td className="py-4 pr-4">{formatDate(task.updated_at)}</td>
              <td className="py-4 text-right">
                <button onClick={() => void onTrace(task.id)} className="underline hover:text-neutral-600">
                  查看 Trace
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SqlAuditTable({
  audits,
  onOpen,
}: {
  audits: SqlPlanAuditRecord[];
  onOpen: (auditId: string) => Promise<void>;
}) {
  if (audits.length === 0) return <EmptyState text="暂无 SQL Plan 审计记录。" />;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left font-mono text-xs">
        <thead>
          <tr className="border-b border-black text-[10px] uppercase tracking-[0.15em] text-neutral-400">
            <th className="pb-3 font-normal">问题</th>
            <th className="pb-3 font-normal">状态</th>
            <th className="pb-3 font-normal">数据源</th>
            <th className="pb-3 font-normal">表</th>
            <th className="pb-3 font-normal">创建时间</th>
            <th className="pb-3 font-normal text-right">详情</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-neutral-100">
          {audits.map((record) => (
            <tr key={record.id} className="hover:bg-neutral-50">
              <td className="py-4 pr-4">
                <div className="font-bold text-black text-sm">{record.question}</div>
                <div className="text-[10px] text-neutral-400 mt-1">{record.id}</div>
              </td>
              <td className="py-4 pr-4">
                <span
                  className={`px-2 py-0.5 border ${
                    record.audit.allowed
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : 'bg-red-50 text-red-700 border-red-200'
                  }`}
                >
                  {auditStatusLabel(record.audit)}
                </span>
              </td>
              <td className="py-4 pr-4 break-all">{record.datasource_id}</td>
              <td className="py-4 pr-4">{record.audit.tables.join(', ') || '-'}</td>
              <td className="py-4 pr-4">{formatDate(record.created_at)}</td>
              <td className="py-4 text-right">
                <button onClick={() => void onOpen(record.id)} className="underline hover:text-neutral-600">
                  查看审计
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SqlBlock({ title, sql }: { title: string; sql: string }) {
  return (
    <div className="border border-neutral-200 p-4">
      <h3 className="text-sm font-bold mb-3">{title}</h3>
      <pre className="bg-black text-white p-4 overflow-x-auto text-xs font-mono">{sql}</pre>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <div className="border border-dashed border-neutral-300 bg-neutral-50 p-10 text-center">
      <p className="text-sm text-neutral-500 font-light">{text}</p>
    </div>
  );
}
