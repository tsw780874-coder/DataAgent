import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Download,
  Eye,
  FileText,
  RefreshCw,
  Search,
  X
} from 'lucide-react';
import { agentApi, AgentTask } from '../api/agentApi';
import { BackendReport, reportApi } from '../api/reportApi';
import { AgentTrace, traceApi } from '../api/traceApi';
import { PageView } from '../types';

interface AnalyticsHubProps {
  onNavigate: (view: PageView) => void;
}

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

export const AnalyticsHub: React.FC<AnalyticsHubProps> = ({
  onNavigate
}) => {
  const [backendReports, setBackendReports] = useState<BackendReport[]>([]);
  const [agentTasks, setAgentTasks] = useState<AgentTask[]>([]);
  const [selectedReport, setSelectedReport] = useState<BackendReport | null>(null);
  const [selectedTrace, setSelectedTrace] = useState<AgentTrace | null>(null);
  const [activeTab, setActiveTab] = useState<'reports' | 'tasks'>('reports');
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isTraceLoading, setIsTraceLoading] = useState(false);
  const [error, setError] = useState('');
  const [traceError, setTraceError] = useState('');

  const filteredReports = useMemo(() => (
    backendReports.filter((report) =>
      report.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      report.summary.toLowerCase().includes(searchQuery.toLowerCase()) ||
      report.question.toLowerCase().includes(searchQuery.toLowerCase())
    )
  ), [backendReports, searchQuery]);

  const loadReports = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [reportsResponse, tasksResponse] = await Promise.all([
        reportApi.list(),
        agentApi.listTasks(),
      ]);
      setBackendReports(reportsResponse);
      setAgentTasks(tasksResponse);
    } catch (err) {
      console.error('Load reports failed:', err);
      setError('无法读取报告中心数据，请确认后端服务已启动，并且当前账号已登录。');
    } finally {
      setIsLoading(false);
    }
  };

  const openReport = async (report: BackendReport) => {
    setSelectedReport(report);
    setSelectedTrace(null);
    setTraceError('');
    setIsTraceLoading(true);
    try {
      setSelectedTrace(await traceApi.get(report.task_id));
    } catch (err) {
      console.error('Load report trace failed:', err);
      setTraceError('Trace 暂不可用。报告仍可查看，但暂时无法读取任务执行轨迹。');
    } finally {
      setIsTraceLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
  }, []);

  const handleExport = async (report: BackendReport) => {
    try {
      const markdown = await reportApi.exportMarkdown(report.id);
      const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${report.id}.md`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export report failed:', err);
      setError('报告导出失败。');
    }
  };

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-6 flex flex-col md:flex-row md:items-end justify-between space-y-4 md:space-y-0">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">REPORTS & INSIGHTS</span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">报告与洞察</h1>
          <p className="text-xs text-neutral-500 font-light mt-1">
            这里只展示由真实 Agent Task 生成的结构化报告，并支持从报告反查完整 Trace。
          </p>
        </div>

        <div className="flex space-x-3 text-xs font-mono">
          <button
            onClick={loadReports}
            disabled={isLoading}
            className="px-4 py-2.5 border bg-white text-neutral-700 border-neutral-200 hover:border-black disabled:opacity-40 flex items-center gap-2"
          >
            <RefreshCw size={13} className={isLoading ? 'animate-spin' : ''} />
            刷新
          </button>
          <button
            onClick={() => setActiveTab('reports')}
            className={`px-4 py-2.5 border transition-all ${
              activeTab === 'reports' ? 'bg-black text-white border-black font-bold' : 'bg-white text-neutral-700 border-neutral-200'
            }`}
          >
            分析报告 ({backendReports.length})
          </button>
          <button
            onClick={() => setActiveTab('tasks')}
            className={`px-4 py-2.5 border transition-all ${
              activeTab === 'tasks' ? 'bg-black text-white border-black font-bold' : 'bg-white text-neutral-700 border-neutral-200'
            }`}
          >
            任务审计 ({agentTasks.length})
          </button>
        </div>
      </div>

      {error && (
        <div className="border border-red-200 bg-red-50 text-red-700 p-4 text-xs font-light">
          {error}
        </div>
      )}

      {activeTab === 'reports' && (
        <div className="space-y-6">
          <div className="flex justify-between items-center bg-neutral-50 p-4 border border-neutral-200">
            <div className="flex items-center space-x-3 w-full max-w-md">
              <Search size={16} className="text-neutral-400" />
              <input
                type="text"
                placeholder="搜索真实报告标题、问题或摘要..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                className="w-full bg-transparent text-xs font-mono focus:outline-none placeholder:text-neutral-400"
              />
            </div>
            <span className="text-[10px] font-mono text-neutral-400">报告总数: {filteredReports.length}</span>
          </div>

          {filteredReports.length === 0 ? (
            <div className="border border-dashed border-neutral-300 bg-neutral-50 p-12 text-center space-y-4">
              <FileText size={28} className="mx-auto text-neutral-400" />
              <div>
                <h2 className="text-2xl font-light tracking-tighter text-black">暂无真实分析报告</h2>
                <p className="mt-2 text-sm text-neutral-500 font-light">
                  请在 AI 分析页面完成一次带真实数据源的分析。报告会由后端 Report API 从已完成的 Agent Task 中返回。
                </p>
              </div>
              <button
                onClick={() => onNavigate('chat')}
                className="bg-black text-white px-6 py-3 text-[10px] font-mono uppercase tracking-[0.2em] hover:bg-neutral-800 transition-colors"
              >
                新建数据分析
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredReports.map((report) => (
                <div
                  key={report.id}
                  className="border border-neutral-200 bg-white p-6 flex flex-col justify-between hover:border-black transition-all group"
                >
                  <div>
                    <div className="flex justify-between items-center mb-3">
                      <span className="text-[9px] font-mono uppercase tracking-widest bg-neutral-100 text-neutral-800 px-2 py-0.5 border border-neutral-200">
                        {report.format}
                      </span>
                      <span className="text-[10px] font-mono text-neutral-400">{formatDate(report.updated_at)}</span>
                    </div>

                    <h3 className="text-lg font-bold tracking-tight text-black group-hover:underline decoration-neutral-300 underline-offset-4">
                      {report.title}
                    </h3>

                    <p className="text-xs text-neutral-500 font-light mt-2 line-clamp-3 leading-relaxed">
                      {report.summary}
                    </p>
                  </div>

                  <div className="mt-6 pt-4 border-t border-neutral-100 flex items-center justify-between text-xs font-mono text-neutral-500">
                    <span className="truncate max-w-[160px]">{report.task_id}</span>
                    <div className="flex items-center gap-3">
                      <button
                        onClick={() => void openReport(report)}
                        className="text-black font-bold hover:underline flex items-center space-x-1"
                      >
                        <Eye size={12} />
                        <span>查看</span>
                      </button>
                      <button
                        onClick={() => handleExport(report)}
                        className="text-black font-bold hover:underline flex items-center space-x-1"
                      >
                        <Download size={12} />
                        <span>导出</span>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'tasks' && (
        <div className="border border-neutral-200 bg-white p-6 space-y-4">
          <h3 className="text-xs font-mono uppercase tracking-widest text-neutral-400">Agent Task 审计</h3>
          {agentTasks.length === 0 ? (
            <div className="border border-dashed border-neutral-300 bg-neutral-50 p-10 text-center">
              <p className="text-sm text-neutral-500 font-light">
                暂无真实任务审计记录。任务状态来自后端 Agent Task API。
              </p>
            </div>
          ) : (
            <div className="divide-y divide-neutral-200 font-mono text-xs">
              {agentTasks.map((task) => (
                <button
                  key={task.id}
                  onClick={() => void traceApi.get(task.id).then(setSelectedTrace).catch(() => setTraceError('Trace 暂不可用。'))}
                  className="w-full py-4 flex flex-col md:flex-row md:items-center justify-between space-y-2 md:space-y-0 text-left hover:bg-neutral-50"
                >
                  <div>
                    <span className="font-bold text-black text-sm">{task.question}</span>
                    <p className="text-neutral-500 text-xs font-light mt-0.5">
                      {task.id} / datasource: {task.datasource_id || '未指定'}
                    </p>
                  </div>
                  <div className="flex items-center space-x-6 text-neutral-600">
                    <span>{formatDate(task.updated_at)}</span>
                    <span>{taskStatusLabel(task.status)}</span>
                    <Activity size={13} />
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {selectedReport && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-neutral-200 max-w-4xl w-full p-8 space-y-6 shadow-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-neutral-200 pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">
                  报告编号: {selectedReport.id} // 任务: {selectedReport.task_id}
                </span>
                <h2 className="text-2xl font-bold tracking-tight text-black mt-1">{selectedReport.title}</h2>
                <p className="text-xs font-mono text-neutral-500 mt-1">
                  数据源: {selectedReport.datasource_id || '未指定'} // 日期: {formatDate(selectedReport.updated_at)}
                </p>
              </div>
              <button onClick={() => setSelectedReport(null)} className="text-neutral-400 hover:text-black">
                <X size={18} />
              </button>
            </div>

            <div className="space-y-6 text-sm font-light leading-relaxed">
              <div className="p-4 bg-neutral-50 border border-neutral-200">
                <span className="font-mono text-[10px] uppercase text-neutral-400 block mb-1 font-bold">用户问题</span>
                <p className="text-neutral-800">{selectedReport.question}</p>
              </div>

              <div className="p-4 bg-neutral-50 border border-neutral-200">
                <span className="font-mono text-[10px] uppercase text-neutral-400 block mb-1 font-bold">执行摘要</span>
                <p className="text-neutral-800">{selectedReport.summary}</p>
              </div>

              {selectedReport.sections.map((section) => (
                <div key={section.heading} className="space-y-2">
                  <h3 className="font-bold text-base text-black tracking-tight">{section.heading}</h3>
                  <p className="text-neutral-700">{section.body}</p>
                </div>
              ))}

              <div className="border border-neutral-200 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-base text-black tracking-tight">任务 Trace</h3>
                  {isTraceLoading && <span className="text-[10px] font-mono text-neutral-400">读取中...</span>}
                </div>
                {traceError && <p className="text-xs text-red-700">{traceError}</p>}
                {selectedTrace && (
                  <div className="space-y-3">
                    <div className="grid grid-cols-3 gap-3 text-xs font-mono">
                      <span className="bg-neutral-50 border border-neutral-200 p-2">耗时 {selectedTrace.duration_ms}ms</span>
                      <span className="bg-neutral-50 border border-neutral-200 p-2">事件 {selectedTrace.events.length}</span>
                      <span className="bg-neutral-50 border border-neutral-200 p-2">工具 {selectedTrace.tool_calls.length}</span>
                    </div>
                    <div className="space-y-1">
                      {selectedTrace.events.map((event) => (
                        <div key={event.id} className="flex items-center gap-3 text-xs font-mono text-neutral-600">
                          <span className="w-36 shrink-0 text-neutral-400">{formatDate(event.created_at)}</span>
                          <span className="w-40 shrink-0 text-black">{event.node}</span>
                          <span>{taskStatusLabel(event.event)}</span>
                        </div>
                      ))}
                    </div>
                    {selectedTrace.sql && (
                      <pre className="bg-black text-white p-4 overflow-x-auto text-xs font-mono">{selectedTrace.sql}</pre>
                    )}
                  </div>
                )}
              </div>
            </div>

            <div className="pt-4 flex justify-between items-center border-t border-neutral-200 text-xs font-mono">
              <span className="text-neutral-400">格式: {selectedReport.format}</span>
              <button
                onClick={() => handleExport(selectedReport)}
                className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 flex items-center space-x-2"
              >
                <Download size={12} />
                <span>导出 Markdown</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {selectedTrace && !selectedReport && (
        <div className="fixed right-6 bottom-6 max-w-md bg-white border border-neutral-200 shadow-2xl p-5 z-40">
          <div className="flex items-start justify-between gap-4">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">TRACE SNAPSHOT</span>
              <h3 className="text-sm font-bold mt-1">{selectedTrace.user_input}</h3>
            </div>
            <button onClick={() => setSelectedTrace(null)} className="text-neutral-400 hover:text-black">
              <X size={16} />
            </button>
          </div>
          <div className="mt-4 text-xs font-mono text-neutral-600 space-y-1">
            <p>状态：{taskStatusLabel(selectedTrace.status)}</p>
            <p>事件：{selectedTrace.events.length}</p>
            <p>工具调用：{selectedTrace.tool_calls.length}</p>
          </div>
        </div>
      )}
    </div>
  );
};
