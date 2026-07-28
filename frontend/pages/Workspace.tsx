import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Bot,
  Database,
  FileText,
  Plus,
  RefreshCw,
  X
} from 'lucide-react';
import { agentApi, AgentTask } from '../api/agentApi';
import { BackendDataSource, datasourceApi } from '../api/datasourceApi';
import { AgentTrace, traceApi } from '../api/traceApi';
import { PageView } from '../types';

interface WorkspaceProps {
  onNavigate: (view: PageView) => void;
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

function formatDate(value: string): string {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function formatJson(value: unknown): string {
  return JSON.stringify(value, null, 2);
}

export const Workspace: React.FC<WorkspaceProps> = ({
  onNavigate,
}) => {
  const [agentTasks, setAgentTasks] = useState<AgentTask[]>([]);
  const [dataSources, setDataSources] = useState<BackendDataSource[]>([]);
  const [selectedTask, setSelectedTask] = useState<AgentTask | null>(null);
  const [selectedTrace, setSelectedTrace] = useState<AgentTrace | null>(null);
  const [isTraceLoading, setIsTraceLoading] = useState(false);
  const [traceError, setTraceError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const completedTasks = agentTasks.filter((task) => task.status === 'completed').length;
  const failedTasks = agentTasks.filter((task) => task.status === 'failed').length;
  const runningTasks = agentTasks.filter((task) => !['completed', 'failed'].includes(task.status)).length;
  const latestTask = agentTasks[0] || null;

  const statusCards = useMemo(() => ([
    ['分析任务', agentTasks.length, '来自 /api/v1/agent/tasks'],
    ['运行中', runningTasks, '尚未结束的 Agent Task'],
    ['已完成', completedTasks, '真实分析闭环完成数'],
    ['数据源', dataSources.length, '来自 /api/v1/datasources'],
  ]), [agentTasks.length, runningTasks, completedTasks, dataSources.length]);

  const loadDashboard = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [tasksResponse, sourcesResponse] = await Promise.all([
        agentApi.listTasks(),
        datasourceApi.list(),
      ]);
      setAgentTasks(tasksResponse);
      setDataSources(sourcesResponse);
    } catch (err) {
      console.error('Workspace dashboard load failed:', err);
      setError('无法读取工作台统计，请确认后端服务已启动，并且当前账号已登录。');
    } finally {
      setIsLoading(false);
    }
  };

  const openTask = async (task: AgentTask) => {
    setSelectedTask(task);
    setSelectedTrace(null);
    setTraceError('');
    setIsTraceLoading(true);
    try {
      setSelectedTrace(await traceApi.get(task.id));
    } catch (err) {
      console.error('Load trace failed:', err);
      setTraceError('Trace 暂不可用，请确认后端 /api/v1/trace/{task_id} 已启动。');
    } finally {
      setIsTraceLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  return (
    <div className="p-6 md:p-12 space-y-12 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-100 pb-12">
        <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400 mb-6">
          <span>ANALYSIS WORKBENCH // REAL BACKEND STATS</span>
          <button
            onClick={loadDashboard}
            disabled={isLoading}
            className="hover:text-black disabled:opacity-40 flex items-center gap-2"
          >
            <RefreshCw size={12} className={isLoading ? 'animate-spin' : ''} />
            刷新
          </button>
        </div>

        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8">
          <div>
            <h1 className="text-[60px] sm:text-[80px] md:text-[96px] font-bold leading-[0.88] tracking-tighter mb-4 text-black">
              分析工作台<br />
              <span className="font-light text-neutral-300">真实闭环</span>
            </h1>
            <p className="text-xs text-neutral-500 font-light max-w-xl leading-relaxed">
              从后端真实接口读取任务、数据源与执行状态。每个任务都可以查看持久化 Trace，便于复盘 Agent 规划、工具调用与最终报告。
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => onNavigate('chat')}
              className="bg-black text-white px-6 py-3 text-[10px] font-mono uppercase tracking-[0.2em] hover:bg-neutral-800 transition-colors flex items-center space-x-2"
            >
              <Plus size={14} />
              <span>开始分析</span>
            </button>
            <button
              onClick={() => onNavigate('data')}
              className="border border-black text-black px-6 py-3 text-[10px] font-mono uppercase tracking-[0.2em] hover:bg-black hover:text-white transition-colors flex items-center space-x-2"
            >
              <Database size={14} />
              <span>接入数据源</span>
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="border border-red-200 bg-red-50 text-red-700 p-4 text-xs font-light">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-px bg-neutral-100 border border-neutral-100 overflow-hidden">
        {statusCards.map(([label, value, hint]) => (
          <div key={label as string} className="p-8 bg-white flex flex-col justify-between hover:bg-neutral-50 transition-colors">
            <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{label as string}</div>
            <div className="my-6">
              <div className="text-5xl font-light tracking-tighter font-mono text-black">{value as number}</div>
              <div className="w-12 h-[1px] bg-black my-4" />
            </div>
            <div className="text-[10px] font-mono text-neutral-400">{hint as string}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-12">
        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center justify-between border-b border-neutral-200 pb-3">
            <h2 className="text-xl font-semibold tracking-tight">最近分析任务</h2>
            <span className="text-xs font-mono bg-neutral-100 text-neutral-600 px-2 py-0.5 border border-neutral-200">
              {agentTasks.length} 项
            </span>
          </div>

          {agentTasks.length === 0 ? (
            <div className="border border-dashed border-neutral-300 bg-neutral-50 p-12 text-center space-y-4">
              <BarChart3 size={28} className="mx-auto text-neutral-400" />
              <div>
                <h2 className="text-2xl font-light tracking-tighter text-black">暂无真实分析任务</h2>
                <p className="mt-2 text-sm text-neutral-500 font-light">
                  请先接入真实数据源，然后在 AI 分析页面发起第一个 Agent Task。
                </p>
              </div>
              <button
                onClick={() => onNavigate('chat')}
                className="bg-black text-white px-6 py-3 text-[10px] font-mono uppercase tracking-[0.2em] hover:bg-neutral-800 transition-colors"
              >
                发起第一个数据分析
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              {agentTasks.slice(0, 8).map((task) => (
                <button
                  key={task.id}
                  onClick={() => void openTask(task)}
                  className="w-full border border-neutral-200 p-5 bg-white hover:border-black hover:bg-neutral-50/50 text-left transition-all duration-200 group"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[9px] font-mono uppercase tracking-widest px-2 py-0.5 bg-neutral-100 text-neutral-700">
                      {taskStatusLabel(task.status)}
                    </span>
                    <span className="text-xs font-mono text-neutral-500">{formatDate(task.updated_at)}</span>
                  </div>
                  <h3 className="text-base font-medium text-black group-hover:underline decoration-neutral-300 underline-offset-4">
                    {task.question}
                  </h3>
                  <p className="text-xs text-neutral-500 font-light mt-1 break-all">
                    {task.id} / datasource: {task.datasource_id || '未指定'}
                  </p>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div className="flex items-center justify-between border-b border-neutral-200 pb-3">
            <h2 className="text-xl font-semibold tracking-tight">运行状态</h2>
            <span className="text-xs font-mono text-neutral-400">Backend API</span>
          </div>

          <div className="border border-neutral-200 bg-white p-6 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-black">最近任务</span>
              <Bot size={16} className="text-neutral-500" />
            </div>
            {latestTask ? (
              <div className="space-y-2">
                <div className="text-sm font-medium text-black">{taskStatusLabel(latestTask.status)}</div>
                <div className="text-xs text-neutral-500 font-light line-clamp-3">{latestTask.question}</div>
                {latestTask.error && (
                  <div className="border border-red-200 bg-red-50 text-red-700 p-3 text-xs">
                    {latestTask.error}
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-neutral-500 font-light">暂无任务状态。</p>
            )}
          </div>

          <div className="border border-neutral-200 bg-white p-6 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-black">Trace 可观测性</span>
              <Activity size={16} className="text-neutral-500" />
            </div>
            <p className="text-xs text-neutral-500 font-light leading-relaxed">
              Trace 已从内存展示升级为后端持久化查询。点击任意任务即可查看事件流、工具调用、SQL、分析与报告。
            </p>
          </div>

          <div className="p-6 border border-neutral-200 bg-neutral-50 space-y-4">
            <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400 block">
              快捷入口
            </span>

            {[
              ['开始分析', 'chat', BarChart3],
              ['接入数据源', 'data', Database],
              ['查看报告', 'analytics', FileText],
            ].map(([label, view, Icon]) => (
              <button
                key={label as string}
                onClick={() => onNavigate(view as PageView)}
                className="w-full bg-white border border-neutral-200 p-3 text-left hover:border-black transition-colors flex items-center justify-between group"
              >
                <div className="flex items-center space-x-3">
                  <Icon size={16} className="text-black" />
                  <span className="text-xs font-medium">{label as string}</span>
                </div>
                <ArrowUpRight size={14} className="text-neutral-400 group-hover:text-black" />
              </button>
            ))}
          </div>
        </div>
      </div>

      {selectedTask && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-neutral-200 max-w-4xl w-full p-8 space-y-6 shadow-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-neutral-200 pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">
                  任务编号：{selectedTask.id}
                </span>
                <h2 className="text-2xl font-bold tracking-tight text-black mt-1">{selectedTask.question}</h2>
              </div>
              <button onClick={() => setSelectedTask(null)} className="text-neutral-400 hover:text-black">
                <X size={18} />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
              <div className="border border-neutral-200 p-3">状态：{taskStatusLabel(selectedTask.status)}</div>
              <div className="border border-neutral-200 p-3 break-all">数据源：{selectedTask.datasource_id || '未指定'}</div>
              <div className="border border-neutral-200 p-3">更新：{formatDate(selectedTask.updated_at)}</div>
            </div>

            {isTraceLoading && <p className="text-xs text-neutral-500 font-mono">正在读取 Trace...</p>}
            {traceError && <div className="border border-red-200 bg-red-50 text-red-700 p-3 text-xs">{traceError}</div>}

            {selectedTrace && (
              <div className="space-y-5">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="border border-neutral-200 bg-neutral-50 p-4">
                    <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">耗时</div>
                    <div className="mt-2 text-2xl font-light font-mono">{selectedTrace.duration_ms}ms</div>
                  </div>
                  <div className="border border-neutral-200 bg-neutral-50 p-4">
                    <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">事件数</div>
                    <div className="mt-2 text-2xl font-light font-mono">{selectedTrace.events.length}</div>
                  </div>
                  <div className="border border-neutral-200 bg-neutral-50 p-4">
                    <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">工具调用</div>
                    <div className="mt-2 text-2xl font-light font-mono">{selectedTrace.tool_calls.length}</div>
                  </div>
                </div>

                <div className="border border-neutral-200 p-4">
                  <h3 className="text-sm font-bold text-black mb-3">Workflow Trace</h3>
                  <div className="space-y-2">
                    {selectedTrace.events.map((event) => (
                      <div key={event.id} className="flex items-start gap-3 text-xs border-l border-neutral-200 pl-3">
                        <span className="font-mono text-neutral-400 w-36 shrink-0">{formatDate(event.created_at)}</span>
                        <span className="font-mono text-black w-40 shrink-0">{event.node}</span>
                        <span className="text-neutral-600">{taskStatusLabel(event.event)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {selectedTrace.sql && (
                  <div className="border border-neutral-200 p-4">
                    <h3 className="text-sm font-bold text-black mb-3">SQL</h3>
                    <pre className="bg-black text-white p-4 overflow-x-auto text-xs font-mono">{selectedTrace.sql}</pre>
                  </div>
                )}

                {selectedTrace.report && (
                  <div className="border border-neutral-200 bg-neutral-50 p-4 space-y-2">
                    <h3 className="font-bold text-black">{selectedTrace.report.title}</h3>
                    <p className="text-sm text-neutral-700 font-light">{selectedTrace.report.summary}</p>
                  </div>
                )}

                {selectedTrace.tool_calls.length > 0 && (
                  <details className="border border-neutral-200 p-4">
                    <summary className="cursor-pointer text-sm font-bold text-black">查看工具调用参数</summary>
                    <pre className="mt-4 bg-neutral-950 text-neutral-100 p-4 overflow-x-auto text-xs font-mono">
                      {formatJson(selectedTrace.tool_calls)}
                    </pre>
                  </details>
                )}
              </div>
            )}

            {selectedTask.error && <p className="text-red-700 text-sm">{selectedTask.error}</p>}
          </div>
        </div>
      )}
    </div>
  );
};
