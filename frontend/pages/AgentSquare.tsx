import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BriefcaseBusiness,
  CheckCircle2,
  Cpu,
  Database,
  Film,
  Gamepad2,
  GraduationCap,
  HeartPulse,
  LineChart,
  Loader2,
  Plane,
  Play,
  RefreshCw,
  Search,
  ShoppingCart,
  Trophy,
  Users,
  Workflow,
} from 'lucide-react';
import { domainApi, DomainPluginInfo } from '../api/domainApi';
import { BackendDataSource, datasourceApi } from '../api/datasourceApi';
import {
  UniversalAnalysisCapability,
  UniversalAnalysisResult,
  UniversalWorkflowTemplate,
  universalAnalysisApi,
} from '../api/universalAnalysisApi';
import { PageView } from '../types';

interface AgentSquareProps {
  onNavigate: (view: PageView) => void;
}

const iconByDomain: Record<string, React.ReactNode> = {
  enterprise: <BriefcaseBusiness size={20} />,
  finance: <LineChart size={20} />,
  technology: <Cpu size={20} />,
  gaming: <Gamepad2 size={20} />,
  entertainment: <Film size={20} />,
  healthcare: <HeartPulse size={20} />,
  education: <GraduationCap size={20} />,
  ecommerce: <ShoppingCart size={20} />,
  human_resources: <Users size={20} />,
  sports: <Trophy size={20} />,
  travel: <Plane size={20} />,
};

const defaultSql = 'SELECT date, revenue AS metric FROM sales_daily ORDER BY date';

export const AgentSquare: React.FC<AgentSquareProps> = ({ onNavigate }) => {
  const [domains, setDomains] = useState<DomainPluginInfo[]>([]);
  const [templates, setTemplates] = useState<UniversalWorkflowTemplate[]>([]);
  const [capabilities, setCapabilities] = useState<UniversalAnalysisCapability | null>(null);
  const [dataSources, setDataSources] = useState<BackendDataSource[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDomain, setSelectedDomain] = useState<DomainPluginInfo | null>(null);
  const [selectedDatasourceId, setSelectedDatasourceId] = useState('');
  const [question, setQuestion] = useState('分析企业销售收入趋势');
  const [sql, setSql] = useState(defaultSql);
  const [metricColumn, setMetricColumn] = useState('metric');
  const [timeColumn, setTimeColumn] = useState('date');
  const [dimensionColumn, setDimensionColumn] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState('');
  const [runError, setRunError] = useState('');
  const [runResult, setRunResult] = useState<UniversalAnalysisResult | null>(null);

  const activeDomains = domains.filter((domain) => domain.status === 'active').length;
  const plannedDomains = domains.filter((domain) => domain.status !== 'active').length;
  const selectedDataSource = dataSources.find((source) => source.id === selectedDatasourceId) || null;

  const filteredDomains = useMemo(() => {
    const keyword = searchQuery.trim().toLowerCase();
    if (!keyword) return domains;
    return domains.filter((domain) =>
      domain.name.toLowerCase().includes(keyword) ||
      domain.display_name.toLowerCase().includes(keyword) ||
      domain.workflow_name.toLowerCase().includes(keyword) ||
      (domain.description || '').toLowerCase().includes(keyword) ||
      (domain.keywords || []).some((item) => item.toLowerCase().includes(keyword))
    );
  }, [domains, searchQuery]);

  const templatesByIntent = useMemo(() => {
    const mapping: Record<string, UniversalWorkflowTemplate> = {};
    templates.forEach((template) => {
      mapping[template.intent] = template;
    });
    return mapping;
  }, [templates]);

  const loadUniversalLayer = async () => {
    setIsLoading(true);
    setError('');
    try {
      const [domainList, templateList, capabilityList, sourceList] = await Promise.all([
        domainApi.list(),
        universalAnalysisApi.listTemplates(),
        universalAnalysisApi.listCapabilities(),
        datasourceApi.list(),
      ]);
      setDomains(domainList);
      setTemplates(templateList);
      setCapabilities(capabilityList);
      setDataSources(sourceList);
      setSelectedDatasourceId((current) => current || sourceList[0]?.id || '');
    } catch (err) {
      console.error('Load universal analysis layer failed:', err);
      setError('无法读取通用分析能力，请确认后端服务已启动，并且当前账号已登录。');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadUniversalLayer();
  }, []);

  const runUniversalAnalysis = async () => {
    if (!selectedDatasourceId) {
      setRunError('请先在数据源中心创建真实数据源，并在这里选择一个可访问的数据源。');
      return;
    }
    if (!question.trim()) {
      setRunError('请输入分析问题。');
      return;
    }
    if (!sql.trim()) {
      setRunError('请输入只读 SQL。当前前端不会自动生成 SQL，以避免幻觉查询。');
      return;
    }

    setIsRunning(true);
    setRunError('');
    setRunResult(null);
    try {
      const result = await universalAnalysisApi.run({
        question: question.trim(),
        datasource_id: selectedDatasourceId,
        sql: sql.trim(),
        metric_column: metricColumn.trim() || 'metric',
        time_column: timeColumn.trim() || undefined,
        dimension_column: dimensionColumn.trim() || undefined,
      });
      setRunResult(result);
    } catch (err) {
      console.error('Run universal analysis failed:', err);
      setRunError('通用分析链路执行失败。请确认数据源存在、SQL 为只读 SELECT，并且结果包含 metric 字段。');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-8 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">
            UNIVERSAL ANALYSIS WORKFLOW // REAL BACKEND
          </span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">领域能力中心</h1>
          <p className="text-xs text-neutral-500 font-light mt-2 max-w-2xl leading-relaxed">
            这里同时读取 Domain Registry、Workflow Templates、Analysis Capabilities 和真实 DataSource。
            当前页面可以直接试运行通用分析链路；未接入的外部连接器不会返回模拟结果。
          </p>
        </div>

        <button
          onClick={loadUniversalLayer}
          disabled={isLoading}
          className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-40 flex items-center gap-2"
        >
          <RefreshCw size={13} className={isLoading ? 'animate-spin' : ''} />
          刷新能力层
        </button>
      </div>

      {error && (
        <div className="border border-red-200 bg-red-50 text-red-700 p-4 text-xs font-light flex gap-2">
          <AlertTriangle size={14} />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-px bg-neutral-100 border border-neutral-100">
        <StatCard label="领域配置" value={domains.length} />
        <StatCard label="已启用领域" value={activeDomains} />
        <StatCard label="Workflow 模板" value={templates.length} />
        <StatCard label="真实数据源" value={dataSources.length} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1fr_420px] gap-8">
        <div className="space-y-8">
          <div className="flex items-center gap-3 bg-neutral-50 p-4 border border-neutral-200">
            <Search size={16} className="text-neutral-400" />
            <input
              type="text"
              placeholder="搜索领域、关键词或 Workflow..."
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              className="w-full bg-transparent text-xs font-mono focus:outline-none placeholder:text-neutral-400"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {filteredDomains.map((domain) => (
              <button
                key={domain.name}
                onClick={() => setSelectedDomain(domain)}
                className="border border-neutral-200 bg-white p-6 text-left hover:border-black transition-all min-h-[280px] flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start justify-between">
                    <div className="w-12 h-12 bg-neutral-50 border border-neutral-100 flex items-center justify-center text-black">
                      {iconByDomain[domain.name] || <Workflow size={20} />}
                    </div>
                    <span className={`text-[10px] font-mono px-2 py-0.5 border ${
                      domain.status === 'active'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : 'bg-neutral-50 text-neutral-500 border-neutral-200'
                    }`}>
                      {domain.status === 'active' ? 'ACTIVE' : '配置预留'}
                    </span>
                  </div>
                  <h3 className="text-xl font-bold tracking-tight mt-5">{domain.display_name}</h3>
                  <p className="text-xs font-mono text-neutral-400 mt-1">{domain.name} / {domain.workflow_name}</p>
                  <p className="text-xs text-neutral-500 font-light leading-relaxed mt-4 line-clamp-3">
                    {domain.description || domain.analysis_template.goal}
                  </p>
                </div>

                <div className="pt-4 border-t border-neutral-100 mt-5 text-xs font-mono text-neutral-500 flex items-center justify-between">
                  <span>{domain.analysis_types?.length || 0} skills</span>
                  <span>{domain.data_sources?.length || 0} sources</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-6">
          <div className="border border-neutral-200 bg-white p-6 space-y-4">
            <PanelHeader title="通用分析链路试运行" icon={<Play size={14} />} />
            <p className="text-xs text-neutral-500 font-light leading-relaxed">
              这里调用真实 `/universal-analysis/run`。为了安全，当前需要手动输入只读 SQL；
              前端不会自动生成 SQL，也不会用本地模拟数据填充结果。
            </p>

            <Field label="分析问题">
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                rows={2}
                className="w-full border border-neutral-200 bg-neutral-50 p-3 text-xs focus:outline-none focus:border-black"
              />
            </Field>

            <Field label="真实数据源">
              <select
                value={selectedDatasourceId}
                onChange={(event) => setSelectedDatasourceId(event.target.value)}
                className="w-full border border-neutral-200 bg-neutral-50 p-3 text-xs font-mono focus:outline-none focus:border-black"
                disabled={dataSources.length === 0}
              >
                {dataSources.length === 0 ? (
                  <option value="">暂无可访问数据源</option>
                ) : (
                  dataSources.map((source) => (
                    <option key={source.id} value={source.id}>
                      {source.name} / {source.type}
                    </option>
                  ))
                )}
              </select>
            </Field>

            <Field label="只读 SQL">
              <textarea
                value={sql}
                onChange={(event) => setSql(event.target.value)}
                rows={4}
                className="w-full border border-neutral-200 bg-neutral-50 p-3 text-xs font-mono focus:outline-none focus:border-black"
              />
            </Field>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <Field label="Metric">
                <input
                  value={metricColumn}
                  onChange={(event) => setMetricColumn(event.target.value)}
                  className="w-full border border-neutral-200 bg-neutral-50 p-2.5 text-xs font-mono focus:outline-none focus:border-black"
                />
              </Field>
              <Field label="Time">
                <input
                  value={timeColumn}
                  onChange={(event) => setTimeColumn(event.target.value)}
                  className="w-full border border-neutral-200 bg-neutral-50 p-2.5 text-xs font-mono focus:outline-none focus:border-black"
                />
              </Field>
              <Field label="Dimension">
                <input
                  value={dimensionColumn}
                  onChange={(event) => setDimensionColumn(event.target.value)}
                  placeholder="可选"
                  className="w-full border border-neutral-200 bg-neutral-50 p-2.5 text-xs font-mono focus:outline-none focus:border-black"
                />
              </Field>
            </div>

            <button
              onClick={() => void runUniversalAnalysis()}
              disabled={isRunning || !selectedDatasourceId}
              className="w-full bg-black text-white px-6 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30 flex items-center justify-center gap-2"
            >
              {isRunning ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
              运行通用链路
            </button>

            {runError && (
              <div className="border border-red-200 bg-red-50 text-red-700 p-3 text-xs font-light">
                {runError}
              </div>
            )}
          </div>

          <div className="border border-neutral-200 bg-neutral-50 p-6 space-y-4">
            <PanelHeader title="能力清单" icon={<Activity size={14} />} />
            <CapabilityGroup label="Analysis Skills" items={capabilities?.analysis_skills || []} />
            <CapabilityGroup label="Data Connectors" items={capabilities?.data_connectors || []} />
            <CapabilityGroup label="Workflow Templates" items={capabilities?.workflow_templates || []} />
          </div>

          {runResult && <UniversalResultPanel result={runResult} datasource={selectedDataSource} />}
        </div>
      </div>

      <div className="border border-neutral-200 bg-neutral-50 p-6 flex gap-3">
        <Database size={16} className="text-neutral-500 shrink-0 mt-0.5" />
        <p className="text-xs text-neutral-500 font-light leading-relaxed">
          后续可以把这套 Universal API 接入 AIChat：由 Planner/Text-to-SQL 生成经过校验的查询计划，
          再交给 Universal Orchestrator 执行。当前页面先提供可控试运行入口，方便手动验证真实链路。
        </p>
      </div>

      {selectedDomain && (
        <DomainDetailModal
          domain={selectedDomain}
          templatesByIntent={templatesByIntent}
          onClose={() => setSelectedDomain(null)}
          onNavigate={onNavigate}
        />
      )}
    </div>
  );
};

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-white p-6">
      <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{label}</div>
      <div className="text-4xl font-light font-mono mt-4">{value}</div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block space-y-2">
      <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{label}</span>
      {children}
    </label>
  );
}

function PanelHeader({ title, icon }: { title: string; icon?: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between border-b border-neutral-200 pb-3">
      <h3 className="text-xs font-mono uppercase tracking-widest font-bold text-black">{title}</h3>
      {icon}
    </div>
  );
}

function CapabilityGroup({ label, items }: { label: string; items: string[] }) {
  return (
    <div>
      <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400 mb-2">{label}</div>
      {items.length === 0 ? (
        <div className="text-xs text-neutral-500 font-light">等待后端返回能力清单。</div>
      ) : (
        <div className="flex flex-wrap gap-2">
          {items.map((item) => (
            <span key={item} className="border border-neutral-200 bg-white px-2.5 py-1 text-[10px] font-mono text-neutral-600">
              {item}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function UniversalResultPanel({
  result,
  datasource,
}: {
  result: UniversalAnalysisResult;
  datasource: BackendDataSource | null;
}) {
  return (
    <div className="border border-emerald-200 bg-emerald-50/50 p-6 space-y-5">
      <div className="flex items-center gap-2 text-emerald-700">
        <CheckCircle2 size={16} />
        <h3 className="text-sm font-bold">通用链路执行完成</h3>
      </div>

      <div className="grid grid-cols-2 gap-px bg-emerald-100 border border-emerald-100">
        <MiniStat label="Domain" value={result.domain_intent.domain} />
        <MiniStat label="Template" value={result.workflow_template.template_name} />
        <MiniStat label="Rows" value={String(result.data.row_count)} />
        <MiniStat label="Source" value={datasource?.name || result.selected_data_source.source_id} />
      </div>

      <div>
        <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400 mb-2">Analysis Results</div>
        <div className="space-y-2">
          {result.analysis_results.map((item) => (
            <div key={item.skill_name} className="border border-neutral-200 bg-white p-3">
              <div className="text-xs font-bold text-black">{item.skill_name}</div>
              <pre className="mt-2 text-[10px] font-mono text-neutral-600 whitespace-pre-wrap">
                {JSON.stringify(item.summary, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      </div>

      <div className="border border-neutral-200 bg-white p-4">
        <div className="text-xs font-bold text-black">{result.report.title}</div>
        <p className="text-xs text-neutral-600 font-light leading-relaxed mt-2">{result.report.summary}</p>
      </div>

      <div>
        <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400 mb-2">Trace</div>
        <div className="space-y-1">
          {result.trace.steps.map((step, index) => (
            <div key={`${step.name}-${index}`} className="flex items-center gap-2 text-xs font-mono text-neutral-600">
              <span className="w-5 h-5 bg-black text-white flex items-center justify-center text-[10px]">{index + 1}</span>
              <span>{step.name}</span>
              <span className="text-emerald-700">{step.status}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-white p-3">
      <div className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">{label}</div>
      <div className="text-xs font-mono text-black mt-1 truncate">{value}</div>
    </div>
  );
}

function DomainDetailModal({
  domain,
  templatesByIntent,
  onClose,
  onNavigate,
}: {
  domain: DomainPluginInfo;
  templatesByIntent: Record<string, UniversalWorkflowTemplate>;
  onClose: () => void;
  onNavigate: (view: PageView) => void;
}) {
  const matchedTemplates = (domain.analysis_types || [])
    .map((type) => templatesByIntent[`${type}_analysis`])
    .filter(Boolean);

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white border border-neutral-200 max-w-2xl w-full p-8 space-y-6 shadow-2xl max-h-[85vh] overflow-y-auto">
        <div className="flex items-start justify-between border-b border-neutral-200 pb-4">
          <div>
            <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">
              DOMAIN / {domain.name}
            </span>
            <h2 className="text-2xl font-bold tracking-tight mt-1">{domain.display_name}</h2>
            <p className="text-xs font-mono text-neutral-500 mt-1">{domain.workflow_name}</p>
          </div>
          <button onClick={onClose} className="text-xs font-mono text-neutral-400 hover:text-black">
            关闭
          </button>
        </div>

        <div className="space-y-5">
          <div className="border border-neutral-200 bg-neutral-50 p-4">
            <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">领域说明</span>
            <p className="text-sm text-neutral-700 font-light mt-2 leading-relaxed">
              {domain.description || domain.analysis_template.goal}
            </p>
          </div>

          <CapabilityGroup label="Domain Analysis Types" items={domain.analysis_types || []} />
          <CapabilityGroup label="Domain Data Sources" items={domain.data_sources || []} />
          <CapabilityGroup label="Matched Workflow Templates" items={matchedTemplates.map((template) => template.template_name)} />

          {domain.status === 'active' && (
            <button
              onClick={() => {
                onClose();
                onNavigate('chat');
              }}
              className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800"
            >
              前往 AI 分析
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
