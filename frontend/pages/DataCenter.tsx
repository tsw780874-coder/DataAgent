import React, { useEffect, useMemo, useState } from 'react';
import {
  BookOpen,
  CheckCircle2,
  Copy,
  Database,
  FileText,
  Globe2,
  Plus,
  RefreshCw,
  Search,
  Table,
  UploadCloud,
  XCircle,
} from 'lucide-react';
import {
  BackendDataSource,
  DataSourceSample,
  DataSourceSchema,
  DataSourceTestResult,
  datasourceApi,
} from '../api/datasourceApi';
import { DataAssetImportResult, DataAssetRecord, dataAssetsApi } from '../api/dataAssetsApi';
import {
  OnlineSearchConfig,
  OnlineSearchLog,
  OnlineSearchTestResult,
  onlineSearchApi,
} from '../api/onlineSearchApi';
import { RagImportHistoryRecord, RagImportResult, RagSearchResult, ragApi } from '../api/ragApi';

type ActiveTab = 'sources' | 'explorer' | 'online' | 'assets' | 'rag';

const providerOptions = [
  { value: 'auto', label: 'Auto Router' },
  { value: 'tianapi_hot_rank', label: 'TianAPI 全网热搜榜' },
  { value: 'alapi_hot_rank', label: 'ALAPI 今日热榜' },
  { value: 'baidu_qianfan', label: '百度千帆 AppBuilder 搜索' },
  { value: 'brave', label: 'Brave Search API' },
  { value: 'tavily', label: 'Tavily Search' },
];

const emptyOnlineForm = {
  enabled: true,
  provider: 'auto',
  tavily_api_key: '',
  brave_search_api_key: '',
  baidu_qianfan_search_api_key: '',
  tianapi_hot_rank_api_key: '',
  alapi_hot_rank_api_key: '',
  timeout_seconds: 10,
};

const defaultDataAssetsPath = 'C:\\03_Agent\\Data\\DataSources';
const defaultRagPath = 'C:\\03_Agent\\Data\\RAG';

export const DataCenter: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ActiveTab>('sources');
  const [sources, setSources] = useState<BackendDataSource[]>([]);
  const [selectedDataSourceId, setSelectedDataSourceId] = useState('');
  const [schema, setSchema] = useState<DataSourceSchema | null>(null);
  const [sample, setSample] = useState<DataSourceSample | null>(null);
  const [testResult, setTestResult] = useState<DataSourceTestResult | null>(null);
  const [selectedTable, setSelectedTable] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ name: '', databasePath: '' });

  const [onlineConfig, setOnlineConfig] = useState<OnlineSearchConfig | null>(null);
  const [onlineForm, setOnlineForm] = useState(emptyOnlineForm);
  const [onlineLogs, setOnlineLogs] = useState<OnlineSearchLog[]>([]);
  const [onlineTestQuery, setOnlineTestQuery] = useState('当下比较火热的游戏');
  const [onlineTestResult, setOnlineTestResult] = useState<OnlineSearchTestResult | null>(null);
  const [onlineLoading, setOnlineLoading] = useState(false);
  const [onlineError, setOnlineError] = useState('');

  const [assets, setAssets] = useState<DataAssetRecord[]>([]);
  const [assetsPath, setAssetsPath] = useState(defaultDataAssetsPath);
  const [assetsLoading, setAssetsLoading] = useState(false);
  const [assetsImportResult, setAssetsImportResult] = useState<DataAssetImportResult | null>(null);
  const [selectedAssetDomain, setSelectedAssetDomain] = useState('all');

  const [ragPath, setRagPath] = useState(defaultRagPath);
  const [ragLoading, setRagLoading] = useState(false);
  const [ragResult, setRagResult] = useState<RagImportResult | null>(null);
  const [ragHistory, setRagHistory] = useState<RagImportHistoryRecord[]>([]);
  const [ragDryRun, setRagDryRun] = useState(true);
  const [ragSearchQuery, setRagSearchQuery] = useState('新能源股票趋势');
  const [ragSearchDomain, setRagSearchDomain] = useState('finance');
  const [ragSearchResult, setRagSearchResult] = useState<RagSearchResult | null>(null);

  const selectedSource = useMemo(
    () => sources.find((source) => source.id === selectedDataSourceId) || sources[0] || null,
    [sources, selectedDataSourceId],
  );

  const assetDomains = useMemo(() => Array.from(new Set(assets.map((asset) => asset.domain))).sort(), [assets]);
  const filteredAssets = useMemo(
    () => (selectedAssetDomain === 'all' ? assets : assets.filter((asset) => asset.domain === selectedAssetDomain)),
    [assets, selectedAssetDomain],
  );
  const domainStats = useMemo(
    () => assetDomains.map((domain) => ({
      domain,
      assets: assets.filter((asset) => asset.domain === domain),
    })),
    [assetDomains, assets],
  );

  const refreshCurrentTab = async () => {
    if (activeTab === 'online') return loadOnlineSearch();
    if (activeTab === 'assets') return loadAssets();
    if (activeTab === 'rag') return loadRagHistory();
    return loadSources();
  };

  const syncSources = (nextSources: BackendDataSource[]) => {
    setSources(nextSources);
    if (!selectedDataSourceId && nextSources[0]) {
      setSelectedDataSourceId(nextSources[0].id);
    }
  };

  const loadSources = async () => {
    setIsLoading(true);
    setError('');
    try {
      syncSources(await datasourceApi.list());
    } catch (err) {
      console.error('Load datasources failed:', err);
      setError('无法读取数据源列表。请确认后端 FastAPI 已启动，并且当前账号已登录。');
    } finally {
      setIsLoading(false);
    }
  };

  const loadOnlineSearch = async () => {
    setOnlineLoading(true);
    setOnlineError('');
    try {
      const [config, logs] = await Promise.all([onlineSearchApi.getConfig(), onlineSearchApi.listLogs(30)]);
      setOnlineConfig(config);
      setOnlineForm((current) => ({
        ...current,
        enabled: config.enabled,
        provider: config.provider,
        timeout_seconds: config.timeout_seconds,
      }));
      setOnlineLogs(logs);
    } catch (err) {
      console.error('Load online search failed:', err);
      setOnlineError('无法读取在线搜索配置。请确认后端已启动并登录。');
    } finally {
      setOnlineLoading(false);
    }
  };

  const loadAssets = async () => {
    setAssetsLoading(true);
    setError('');
    try {
      setAssets(await dataAssetsApi.list());
    } catch (err) {
      console.error('Load data assets failed:', err);
      setError('无法读取数据资产目录。若后端刚启动，请先由管理员执行一次导入。');
    } finally {
      setAssetsLoading(false);
    }
  };

  const loadRagHistory = async () => {
    setRagLoading(true);
    setError('');
    try {
      setRagHistory(await ragApi.listImports(30));
    } catch (err) {
      console.error('Load RAG import history failed:', err);
      setError('无法读取 RAG 导入历史。该接口需要管理员权限。');
    } finally {
      setRagLoading(false);
    }
  };

  useEffect(() => {
    void loadSources();
    void loadOnlineSearch();
    void loadAssets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.name.trim() || !form.databasePath.trim() || isCreating) return;

    setIsCreating(true);
    setError('');
    try {
      const created = await datasourceApi.create({
        name: form.name.trim(),
        type: 'sqlite',
        config: { database_path: form.databasePath.trim() },
      });
      syncSources([created, ...sources.filter((source) => source.id !== created.id)]);
      setSelectedDataSourceId(created.id);
      setForm({ name: '', databasePath: '' });
      setActiveTab('explorer');
      setSchema(null);
      setSample(null);
      setTestResult(null);
    } catch (err) {
      console.error('Create datasource failed:', err);
      setError('创建数据源失败。请确认 SQLite 文件真实存在，并且后端进程有读取权限。');
    } finally {
      setIsCreating(false);
    }
  };

  const handleTest = async () => {
    if (!selectedSource) return;
    setError('');
    setTestResult(null);
    try {
      setTestResult(await datasourceApi.test(selectedSource.id));
    } catch (err) {
      console.error('Test datasource failed:', err);
      setError('数据源连接测试失败。');
    }
  };

  const handleLoadSchema = async () => {
    if (!selectedSource) return;
    setError('');
    setSchema(null);
    setSample(null);
    try {
      const nextSchema = await datasourceApi.schema(selectedSource.id);
      setSchema(nextSchema);
      setSelectedTable(nextSchema.tables[0]?.name || '');
    } catch (err) {
      console.error('Load schema failed:', err);
      setError('读取 Schema 失败。');
    }
  };

  const handleLoadSample = async () => {
    if (!selectedSource || !selectedTable) return;
    setError('');
    setSample(null);
    try {
      setSample(await datasourceApi.sample(selectedSource.id, selectedTable, 20));
    } catch (err) {
      console.error('Load sample failed:', err);
      setError('读取真实数据采样失败。');
    }
  };

  const handleSaveOnlineConfig = async (event: React.FormEvent) => {
    event.preventDefault();
    setOnlineLoading(true);
    setOnlineError('');
    try {
      const saved = await onlineSearchApi.saveConfig({
        enabled: onlineForm.enabled,
        provider: onlineForm.provider,
        tavily_api_key: onlineForm.tavily_api_key || undefined,
        brave_search_api_key: onlineForm.brave_search_api_key || undefined,
        baidu_qianfan_search_api_key: onlineForm.baidu_qianfan_search_api_key || undefined,
        tianapi_hot_rank_api_key: onlineForm.tianapi_hot_rank_api_key || undefined,
        alapi_hot_rank_api_key: onlineForm.alapi_hot_rank_api_key || undefined,
        timeout_seconds: onlineForm.timeout_seconds,
      });
      setOnlineConfig(saved);
      setOnlineForm((current) => ({
        ...current,
        tavily_api_key: '',
        brave_search_api_key: '',
        baidu_qianfan_search_api_key: '',
        tianapi_hot_rank_api_key: '',
        alapi_hot_rank_api_key: '',
      }));
      await loadOnlineSearch();
    } catch (err) {
      console.error('Save online search failed:', err);
      setOnlineError('保存在线搜索配置失败。');
    } finally {
      setOnlineLoading(false);
    }
  };

  const handleTestOnlineSearch = async () => {
    setOnlineLoading(true);
    setOnlineError('');
    setOnlineTestResult(null);
    try {
      const result = await onlineSearchApi.testConnection(onlineTestQuery, onlineForm.provider);
      setOnlineTestResult(result);
      setOnlineLogs(await onlineSearchApi.listLogs(30));
    } catch (err) {
      console.error('Test online search failed:', err);
      setOnlineError('在线搜索连接测试失败。');
    } finally {
      setOnlineLoading(false);
    }
  };

  const handleImportAssets = async () => {
    setAssetsLoading(true);
    setError('');
    setAssetsImportResult(null);
    try {
      const result = await dataAssetsApi.importAssets({ source_path: assetsPath.trim(), domains: [] });
      setAssetsImportResult(result);
      setAssets(result.assets);
    } catch (err) {
      console.error('Import data assets failed:', err);
      setError('导入数据资产失败。该操作需要管理员权限，并且路径必须能被后端进程访问。');
    } finally {
      setAssetsLoading(false);
    }
  };

  const handleRagScan = async (dryRun = ragDryRun) => {
    setRagLoading(true);
    setError('');
    setRagResult(null);
    try {
      setRagResult(await ragApi.importDocuments({ source_path: ragPath.trim(), domains: [], dry_run: dryRun }));
      setRagHistory(await ragApi.listImports(30));
    } catch (err) {
      console.error('Import RAG failed:', err);
      setError(dryRun
        ? '扫描 RAG 知识库失败。该操作需要管理员权限，并且路径必须能被后端进程访问。'
        : '写入 RAG 向量库失败。请确认 Milvus 已启动、Collection 已初始化，并且当前账号为管理员。');
    } finally {
      setRagLoading(false);
    }
  };

  const handleRagSearch = async () => {
    if (!ragSearchQuery.trim()) return;
    setRagLoading(true);
    setError('');
    setRagSearchResult(null);
    try {
      setRagSearchResult(await ragApi.search({
        query: ragSearchQuery.trim(),
        domain: ragSearchDomain.trim() || null,
        top_k: 5,
      }));
    } catch (err) {
      console.error('Search RAG failed:', err);
      setError('RAG 检索失败。请确认 Milvus 已启动、已写入知识向量，并且当前账号已登录。');
    } finally {
      setRagLoading(false);
    }
  };

  const copyDatasourceId = async (id: string) => {
    try {
      await navigator.clipboard.writeText(id);
    } catch {
      setError(`请手动复制 datasource_id：${id}`);
    }
  };

  const busy = isLoading || onlineLoading || assetsLoading || ragLoading;

  return (
    <div className="p-6 md:p-12 space-y-10 max-w-7xl mx-auto font-sans text-black">
      <div className="border-b border-neutral-200 pb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">DATA CATALOG</span>
          <h1 className="text-4xl font-bold tracking-tighter mt-1">数据目录.</h1>
          <p className="text-xs text-neutral-500 font-light mt-1">
            管理结构化数据库、在线搜索、真实 CSV 数据资产与 RAG 知识库。页面只接入后端真实 API，不生成离线模拟数据。
          </p>
        </div>

        <button
          onClick={() => void refreshCurrentTab()}
          disabled={busy}
          className="bg-black text-white px-6 py-2.5 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-40 transition-colors flex items-center gap-2"
        >
          <RefreshCw size={14} className={busy ? 'animate-spin' : ''} />
          <span>刷新</span>
        </button>
      </div>

      {(error || onlineError) && (
        <div className="border border-red-200 bg-red-50 text-red-700 p-4 text-xs font-light flex items-start gap-2">
          <XCircle size={15} className="mt-0.5 flex-shrink-0" />
          <span>{error || onlineError}</span>
        </div>
      )}

      <div className="flex border-b border-neutral-200 gap-8 text-xs font-mono overflow-x-auto">
        <TabButton active={activeTab === 'sources'} onClick={() => setActiveTab('sources')}>
          1. 数据源 ({sources.length})
        </TabButton>
        <TabButton active={activeTab === 'explorer'} onClick={() => setActiveTab('explorer')}>
          2. Schema / 采样
        </TabButton>
        <TabButton active={activeTab === 'online'} onClick={() => setActiveTab('online')}>
          3. 在线搜索
        </TabButton>
        <TabButton active={activeTab === 'assets'} onClick={() => setActiveTab('assets')}>
          4. 数据资产 ({assets.length})
        </TabButton>
        <TabButton active={activeTab === 'rag'} onClick={() => {
          setActiveTab('rag');
          void loadRagHistory();
        }}>
          5. RAG 知识库
        </TabButton>
      </div>

      {activeTab === 'sources' && (
        <div className="grid grid-cols-1 xl:grid-cols-[360px_1fr] gap-8">
          <form onSubmit={handleCreate} className="border border-neutral-200 bg-white p-6 space-y-5 h-fit">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">CREATE SQLITE DATASOURCE</span>
              <h2 className="text-2xl font-light tracking-tighter mt-1">接入真实 SQLite</h2>
            </div>

            <FieldLabel label="名称">
              <input
                value={form.name}
                onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
                placeholder="企业经营数据库"
                className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs focus:outline-none focus:border-black"
              />
            </FieldLabel>

            <FieldLabel label="SQLite 文件路径">
              <input
                value={form.databasePath}
                onChange={(event) => setForm((current) => ({ ...current, databasePath: event.target.value }))}
                placeholder="C:/path/to/enterprise.sqlite3"
                className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
              />
            </FieldLabel>

            <button
              type="submit"
              disabled={!form.name.trim() || !form.databasePath.trim() || isCreating}
              className="w-full bg-black text-white px-4 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30 transition-colors flex items-center justify-center gap-2"
            >
              <Plus size={14} />
              <span>{isCreating ? '创建中...' : '创建数据源'}</span>
            </button>

            <p className="text-xs text-neutral-500 font-light leading-relaxed">
              本阶段接入后端可访问的真实 SQLite 文件。未来 PostgreSQL、DuckDB、文件与 API 数据源沿用同一 Repository / Connector 边界扩展。
            </p>
          </form>

          <div className="space-y-6">
            {sources.length === 0 ? (
              <EmptyState icon={<Database size={28} />} title="暂无真实数据源" description="请创建一个后端可访问的 SQLite 数据源。创建后可在 AIChat 中生成可审核 SQL Plan。" />
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {sources.map((source) => {
                  const isSelected = selectedSource?.id === source.id;
                  return (
                    <button
                      key={source.id}
                      onClick={() => {
                        setSelectedDataSourceId(source.id);
                        setActiveTab('explorer');
                      }}
                      className={`border bg-white p-6 text-left flex flex-col justify-between hover:border-black transition-all group ${isSelected ? 'border-black' : 'border-neutral-200'}`}
                    >
                      <div>
                        <div className="flex justify-between items-center mb-4">
                          <span className="text-[10px] font-mono uppercase tracking-widest bg-neutral-100 px-2 py-0.5 border border-neutral-200">
                            {source.type}
                          </span>
                          <span className="text-xs font-mono text-emerald-600">API</span>
                        </div>

                        <h3 className="text-xl font-bold tracking-tight text-black group-hover:underline underline-offset-4 decoration-neutral-300">
                          {source.name}
                        </h3>

                        <div className="mt-4 pt-4 border-t border-neutral-100 font-mono text-xs space-y-2 text-neutral-600">
                          <div className="break-all">
                            datasource_id：<span className="text-black font-bold">{source.id}</span>
                          </div>
                          <div className="break-all">
                            path：<span className="text-black">{String(source.config_summary.database_path || '')}</span>
                          </div>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'explorer' && (
        <div className="space-y-6">
          <div className="p-6 border border-neutral-200 bg-white space-y-6">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 font-mono text-xs">
              <div>
                <span className="text-neutral-400 block text-[10px]">当前数据源</span>
                <span className="text-lg font-bold text-black">{selectedSource?.name || '未选择真实数据源'}</span>
                {selectedSource && (
                  <button onClick={() => copyDatasourceId(selectedSource.id)} className="ml-3 inline-flex items-center gap-1 text-[10px] text-neutral-500 hover:text-black">
                    <Copy size={11} />
                    复制 datasource_id
                  </button>
                )}
              </div>

              <select
                value={selectedSource?.id || ''}
                onChange={(event) => {
                  setSelectedDataSourceId(event.target.value);
                  setSchema(null);
                  setSample(null);
                  setTestResult(null);
                }}
                className="border border-neutral-200 p-2 text-xs font-mono bg-neutral-50"
                disabled={sources.length === 0}
              >
                {sources.length === 0 ? (
                  <option value="">暂无真实数据源</option>
                ) : (
                  sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)
                )}
              </select>
            </div>

            <div className="flex flex-wrap gap-3">
              <ActionButton onClick={handleTest} disabled={!selectedSource} icon={<CheckCircle2 size={13} />}>测试连接</ActionButton>
              <ActionButton onClick={handleLoadSchema} disabled={!selectedSource} icon={<Table size={13} />}>读取 Schema</ActionButton>
              <ActionButton onClick={handleLoadSample} disabled={!selectedSource || !selectedTable} icon={<Search size={13} />}>读取采样</ActionButton>
            </div>

            {testResult && (
              <div className="border border-emerald-200 bg-emerald-50 text-emerald-700 p-4 text-xs">
                {testResult.message}，发现 {testResult.table_count} 张表。
              </div>
            )}

            {!selectedSource && (
              <EmptyState icon={<Table size={24} />} title="暂无真实 Schema" description="请先创建或选择真实数据源。" />
            )}

            {schema && (
              <div className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-6">
                <div className="border border-neutral-200 divide-y divide-neutral-100">
                  {schema.tables.map((tableSchema) => (
                    <button
                      key={tableSchema.name}
                      onClick={() => {
                        setSelectedTable(tableSchema.name);
                        setSample(null);
                      }}
                      className={`w-full text-left p-4 hover:bg-neutral-50 ${selectedTable === tableSchema.name ? 'bg-neutral-100' : ''}`}
                    >
                      <div className="text-sm font-bold text-black">{tableSchema.name}</div>
                      <div className="text-[10px] font-mono text-neutral-400 mt-1">{tableSchema.columns.length} columns</div>
                    </button>
                  ))}
                </div>

                <div className="border border-neutral-200 p-5">
                  <h3 className="text-sm font-bold text-black mb-4">{selectedTable || '请选择表'}</h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-neutral-200 text-left font-mono text-neutral-400">
                          <th className="py-2">字段</th>
                          <th className="py-2">类型</th>
                          <th className="py-2">可空</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(schema.tables.find((tableSchema) => tableSchema.name === selectedTable)?.columns || []).map((column) => (
                          <tr key={column.name} className="border-b border-neutral-100">
                            <td className="py-2 font-mono text-black">{column.name}</td>
                            <td className="py-2 text-neutral-600">{column.data_type}</td>
                            <td className="py-2 text-neutral-600">{column.nullable ? 'YES' : 'NO'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {sample && (
              <div className="border border-neutral-200 p-5 space-y-4">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-400">REAL SAMPLE SQL</span>
                  <pre className="mt-2 bg-neutral-50 border border-neutral-100 p-3 text-xs overflow-x-auto">{sample.sql}</pre>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-neutral-200 text-left font-mono text-neutral-400">
                        {Object.keys(sample.rows[0] || {}).map((key) => <th key={key} className="py-2 pr-4">{key}</th>)}
                      </tr>
                    </thead>
                    <tbody>
                      {sample.rows.map((row, index) => (
                        <tr key={index} className="border-b border-neutral-100">
                          {Object.entries(row).map(([key, value]) => <td key={key} className="py-2 pr-4 text-neutral-700">{String(value)}</td>)}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'online' && (
        <div className="grid grid-cols-1 xl:grid-cols-[420px_1fr] gap-8">
          <form onSubmit={handleSaveOnlineConfig} className="border border-neutral-200 bg-white p-6 space-y-5 h-fit">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">ONLINE SEARCH PROVIDER</span>
              <h2 className="text-2xl font-light tracking-tighter mt-1">在线搜索数据源</h2>
              <p className="text-xs text-neutral-500 mt-2 leading-relaxed">
                用于热点舆情、游戏热度、新闻趋势等没有结构化数据库的问题。AIChat 会自动判断是否需要在线搜索。
              </p>
            </div>

            <label className="flex items-center justify-between border border-neutral-200 bg-neutral-50 p-3 text-xs">
              <span>
                <span className="block font-bold text-black">启用在线搜索</span>
                <span className="text-neutral-500">关闭后，AIChat 会提示缺少在线搜索数据源。</span>
              </span>
              <input
                type="checkbox"
                checked={onlineForm.enabled}
                onChange={(event) => setOnlineForm((current) => ({ ...current, enabled: event.target.checked }))}
                className="h-4 w-4"
              />
            </label>

            <FieldLabel label="Provider 路由">
              <select
                value={onlineForm.provider}
                onChange={(event) => setOnlineForm((current) => ({ ...current, provider: event.target.value }))}
                className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
              >
                {providerOptions.map((provider) => <option key={provider.value} value={provider.value}>{provider.label}</option>)}
              </select>
            </FieldLabel>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <SecretField label="TianAPI Key" value={onlineForm.tianapi_hot_rank_api_key} onChange={(value) => setOnlineForm((current) => ({ ...current, tianapi_hot_rank_api_key: value }))} configured={Boolean(onlineConfig?.configured_providers.tianapi_hot_rank)} />
              <SecretField label="ALAPI Key" value={onlineForm.alapi_hot_rank_api_key} onChange={(value) => setOnlineForm((current) => ({ ...current, alapi_hot_rank_api_key: value }))} configured={Boolean(onlineConfig?.configured_providers.alapi_hot_rank)} />
              <SecretField label="百度千帆 Key" value={onlineForm.baidu_qianfan_search_api_key} onChange={(value) => setOnlineForm((current) => ({ ...current, baidu_qianfan_search_api_key: value }))} configured={Boolean(onlineConfig?.configured_providers.baidu_qianfan)} />
              <SecretField label="Brave Key" value={onlineForm.brave_search_api_key} onChange={(value) => setOnlineForm((current) => ({ ...current, brave_search_api_key: value }))} configured={Boolean(onlineConfig?.configured_providers.brave)} />
              <SecretField label="Tavily Key" value={onlineForm.tavily_api_key} onChange={(value) => setOnlineForm((current) => ({ ...current, tavily_api_key: value }))} configured={Boolean(onlineConfig?.configured_providers.tavily)} />
              <FieldLabel label="超时秒数">
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={onlineForm.timeout_seconds}
                  onChange={(event) => setOnlineForm((current) => ({ ...current, timeout_seconds: Number(event.target.value) || 10 }))}
                  className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
                />
              </FieldLabel>
            </div>

            <button disabled={onlineLoading} className="w-full bg-black text-white px-4 py-3 text-xs font-mono uppercase tracking-widest hover:bg-neutral-800 disabled:opacity-30">
              保存在线搜索配置
            </button>
          </form>

          <div className="space-y-6">
            <div className="border border-neutral-200 bg-white p-6 space-y-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">CONNECTION TEST</span>
                  <h3 className="text-xl font-light tracking-tighter mt-1">测试连接</h3>
                </div>
                <span className={`text-[10px] font-mono px-2 py-1 border ${onlineConfig?.enabled ? 'border-emerald-200 text-emerald-700 bg-emerald-50' : 'border-neutral-200 text-neutral-500 bg-neutral-50'}`}>
                  {onlineConfig?.enabled ? 'ENABLED' : 'DISABLED'}
                </span>
              </div>
              <div className="flex flex-col md:flex-row gap-3">
                <input
                  value={onlineTestQuery}
                  onChange={(event) => setOnlineTestQuery(event.target.value)}
                  className="flex-1 bg-neutral-50 border border-neutral-200 p-3 text-xs focus:outline-none focus:border-black"
                  placeholder="例如：当下比较火热的游戏"
                />
                <ActionButton onClick={handleTestOnlineSearch} disabled={onlineLoading || !onlineTestQuery.trim()} icon={<Globe2 size={13} />}>
                  测试连接
                </ActionButton>
              </div>
              {onlineTestResult && (
                <div className={`border p-4 text-xs ${onlineTestResult.ok ? 'border-emerald-200 bg-emerald-50 text-emerald-700' : 'border-amber-200 bg-amber-50 text-amber-800'}`}>
                  {onlineTestResult.message}；Provider：{onlineTestResult.provider}；结果数：{onlineTestResult.result_count}
                </div>
              )}
            </div>

            <div className="border border-neutral-200 bg-white p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">CALL LOGS</span>
                  <h3 className="text-xl font-light tracking-tighter mt-1">调用日志</h3>
                </div>
                <button onClick={() => void loadOnlineSearch()} className="text-[10px] font-mono text-neutral-400 hover:text-black flex items-center gap-1">
                  <RefreshCw size={11} />
                  刷新日志
                </button>
              </div>

              {onlineLogs.length === 0 ? (
                <EmptyState icon={<Globe2 size={24} />} title="暂无在线搜索调用" description="执行测试连接或在 AIChat 中触发在线搜索后，这里会显示真实调用日志。" />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-neutral-200 text-left font-mono text-neutral-400">
                        <th className="py-2 pr-4">时间</th>
                        <th className="py-2 pr-4">Provider</th>
                        <th className="py-2 pr-4">问题</th>
                        <th className="py-2 pr-4">状态</th>
                        <th className="py-2 pr-4">结果数</th>
                      </tr>
                    </thead>
                    <tbody>
                      {onlineLogs.map((log) => (
                        <tr key={log.id} className="border-b border-neutral-100">
                          <td className="py-2 pr-4 font-mono text-neutral-500">{new Date(log.created_at).toLocaleString()}</td>
                          <td className="py-2 pr-4 font-mono text-black">{log.provider}</td>
                          <td className="py-2 pr-4 text-neutral-700 max-w-sm truncate" title={log.query}>{log.query}</td>
                          <td className={`py-2 pr-4 font-mono ${log.ok ? 'text-emerald-700' : 'text-red-700'}`}>{log.ok ? 'OK' : 'FAILED'}</td>
                          <td className="py-2 pr-4 text-neutral-600">{log.result_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'assets' && (
        <div className="grid grid-cols-1 xl:grid-cols-[420px_1fr] gap-8">
          <div className="border border-neutral-200 bg-white p-6 space-y-5 h-fit">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">REAL CSV DATA ASSETS</span>
              <h2 className="text-2xl font-light tracking-tighter mt-1">真实数据资产导入</h2>
              <p className="text-xs text-neutral-500 mt-2 leading-relaxed">
                从你准备的 DataSources 目录扫描 CSV 与 metadata.json，并注册为后端可发现的数据资产。普通用户可查看，导入需要管理员权限。
              </p>
            </div>

            <FieldLabel label="DataSources 路径">
              <input
                value={assetsPath}
                onChange={(event) => setAssetsPath(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
              />
            </FieldLabel>

            <div className="grid grid-cols-2 gap-3">
              <ActionButton onClick={loadAssets} disabled={assetsLoading} icon={<RefreshCw size={13} />}>读取目录</ActionButton>
              <ActionButton onClick={handleImportAssets} disabled={assetsLoading || !assetsPath.trim()} icon={<UploadCloud size={13} />}>管理员导入</ActionButton>
            </div>

            {assetsImportResult && (
              <ResultBox tone={assetsImportResult.errors.length ? 'warn' : 'ok'}>
                导入完成：发现 {assetsImportResult.assets_found} 个资产，注册 {assetsImportResult.assets_imported} 个。
                {assetsImportResult.errors.length > 0 && <pre className="mt-2 whitespace-pre-wrap">{assetsImportResult.errors.slice(0, 5).join('\n')}</pre>}
              </ResultBox>
            )}
          </div>

          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <MetricCard label="已注册数据集" value={String(assets.length)} />
              <MetricCard label="覆盖领域" value={String(assetDomains.length)} />
              <MetricCard label="总字段数" value={String(assets.reduce((sum, asset) => sum + asset.column_count, 0))} />
            </div>

            {assets.length === 0 ? (
              <EmptyState icon={<FileText size={28} />} title="尚未注册真实数据资产" description="请管理员点击“管理员导入”。前端不会用静态列表伪造数据覆盖情况。" />
            ) : (
              <>
                <div className="border border-neutral-200 bg-white p-5 space-y-4">
                  <div className="flex items-center justify-between gap-3 flex-wrap">
                    <div>
                      <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">DOMAIN COVERAGE</span>
                      <h3 className="text-xl font-light tracking-tighter mt-1">领域覆盖</h3>
                    </div>
                    <select
                      value={selectedAssetDomain}
                      onChange={(event) => setSelectedAssetDomain(event.target.value)}
                      className="border border-neutral-200 p-2 text-xs font-mono bg-neutral-50"
                    >
                      <option value="all">全部领域</option>
                      {assetDomains.map((domain) => <option key={domain} value={domain}>{domain}</option>)}
                    </select>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                    {domainStats.map(({ domain, assets: domainAssets }) => (
                      <button
                        key={domain}
                        onClick={() => setSelectedAssetDomain(domain)}
                        className={`border p-4 text-left hover:border-black ${selectedAssetDomain === domain ? 'border-black' : 'border-neutral-200'}`}
                      >
                        <div className="font-mono text-xs text-neutral-400">{domain}</div>
                        <div className="mt-1 text-2xl font-bold tracking-tight">{domainAssets.length}</div>
                        <div className="mt-1 text-[10px] text-neutral-500">CSV 数据集</div>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="border border-neutral-200 bg-white p-5">
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-neutral-200 text-left font-mono text-neutral-400">
                          <th className="py-2 pr-4">数据集</th>
                          <th className="py-2 pr-4">领域</th>
                          <th className="py-2 pr-4">来源</th>
                          <th className="py-2 pr-4">行 / 字段</th>
                          <th className="py-2 pr-4">文件</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredAssets.slice(0, 80).map((asset) => (
                          <tr key={asset.dataset_id} className="border-b border-neutral-100">
                            <td className="py-3 pr-4">
                              <div className="font-bold text-black">{asset.title}</div>
                              <div className="font-mono text-[10px] text-neutral-400">{asset.dataset_id}</div>
                            </td>
                            <td className="py-3 pr-4 text-neutral-700">{asset.domain}{asset.subdomain ? ` / ${asset.subdomain}` : ''}</td>
                            <td className="py-3 pr-4">
                              {asset.source_url ? (
                                <a href={asset.source_url} target="_blank" rel="noreferrer" className="text-black underline underline-offset-4 decoration-neutral-300">
                                  {asset.source_name || 'source'}
                                </a>
                              ) : (
                                <span className="text-neutral-500">{asset.source_name || '-'}</span>
                              )}
                            </td>
                            <td className="py-3 pr-4 font-mono text-neutral-600">{asset.row_count} / {asset.column_count}</td>
                            <td className="py-3 pr-4 font-mono text-neutral-500 max-w-xs truncate" title={asset.csv_path}>{asset.csv_path}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {filteredAssets.length > 80 && (
                    <p className="mt-3 text-[10px] text-neutral-400 font-mono">当前仅展示前 80 条，完整资产已在后端注册。</p>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {activeTab === 'rag' && (
        <div className="grid grid-cols-1 xl:grid-cols-[420px_1fr] gap-8">
          <div className="border border-neutral-200 bg-white p-6 space-y-5 h-fit">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">RAG KNOWLEDGE IMPORT</span>
              <h2 className="text-2xl font-light tracking-tighter mt-1">RAG 知识库导入</h2>
              <p className="text-xs text-neutral-500 mt-2 leading-relaxed">
                扫描真实 Markdown 知识文档，执行 Parser → Chunk → Embedding。关闭 dry-run 后会写入 Milvus Collection。
              </p>
            </div>

            <FieldLabel label="RAG 路径">
              <input
                value={ragPath}
                onChange={(event) => setRagPath(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
              />
            </FieldLabel>

            <label className="flex items-center justify-between border border-neutral-200 bg-neutral-50 p-3 text-xs">
              <span>
                <span className="block font-bold text-black">Dry-run 扫描</span>
                <span className="text-neutral-500">开启时只统计文档、分块和向量数量，不写入 Milvus。</span>
              </span>
              <input
                type="checkbox"
                checked={ragDryRun}
                onChange={(event) => setRagDryRun(event.target.checked)}
                className="h-4 w-4"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <ActionButton onClick={() => handleRagScan(true)} disabled={ragLoading || !ragPath.trim()} icon={<BookOpen size={13} />}>扫描统计</ActionButton>
              <ActionButton onClick={() => handleRagScan(false)} disabled={ragLoading || !ragPath.trim()} icon={<UploadCloud size={13} />}>写入 Milvus</ActionButton>
            </div>

            <p className="text-[10px] text-neutral-500 leading-relaxed">
              “写入 Milvus”依赖后端 Milvus 连接和 Collection 初始化；若未启动 Milvus，请先用 dry-run 验证知识库结构。
            </p>
          </div>

          <div className="space-y-6">
            <div className="border border-neutral-200 bg-white p-6 space-y-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">VECTOR SEARCH</span>
                <h3 className="text-xl font-light tracking-tighter mt-1">RAG 检索测试</h3>
                <p className="text-xs text-neutral-500 mt-1">调用后端真实 `/rag/search`，从 Milvus 知识向量中检索上下文。</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-[1fr_180px_auto] gap-3">
                <input
                  value={ragSearchQuery}
                  onChange={(event) => setRagSearchQuery(event.target.value)}
                  className="bg-neutral-50 border border-neutral-200 p-3 text-xs focus:outline-none focus:border-black"
                  placeholder="例如：新能源股票趋势"
                />
                <input
                  value={ragSearchDomain}
                  onChange={(event) => setRagSearchDomain(event.target.value)}
                  className="bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
                  placeholder="domain，可留空"
                />
                <ActionButton onClick={handleRagSearch} disabled={ragLoading || !ragSearchQuery.trim()} icon={<Search size={13} />}>检索</ActionButton>
              </div>

              {ragSearchResult && (
                <div className="space-y-3">
                  <div className="text-[10px] font-mono text-neutral-400">
                    Query：{ragSearchResult.query}；Domain：{ragSearchResult.domain || 'all'}；TopK：{ragSearchResult.top_k}；命中：{ragSearchResult.chunks.length}
                  </div>
                  {ragSearchResult.chunks.length === 0 ? (
                    <ResultBox tone="warn">没有检索到知识片段。请确认已关闭 dry-run 并成功写入 Milvus。</ResultBox>
                  ) : (
                    ragSearchResult.chunks.map((chunk) => (
                      <div key={chunk.chunk_id} className="border border-neutral-200 p-4">
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <div className="font-bold text-sm text-black">{chunk.title || chunk.document_id}</div>
                            <div className="font-mono text-[10px] text-neutral-400 mt-1">{chunk.domain} · score {chunk.score.toFixed(3)}</div>
                          </div>
                          {chunk.source_url && (
                            <a href={chunk.source_url} target="_blank" rel="noreferrer" className="text-[10px] font-mono underline underline-offset-4 text-neutral-600 hover:text-black">
                              SOURCE
                            </a>
                          )}
                        </div>
                        <p className="mt-3 text-xs text-neutral-600 leading-relaxed line-clamp-4">{chunk.content}</p>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            {ragResult ? (
              <>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <MetricCard label="文档数" value={String(ragResult.documents_found)} />
                  <MetricCard label="解析成功" value={String(ragResult.documents_parsed)} />
                  <MetricCard label="Chunks" value={String(ragResult.chunks_created)} />
                  <MetricCard label="已写入" value={String(ragResult.chunks_inserted)} />
                </div>

                <div className="border border-neutral-200 bg-white p-6 space-y-4">
                  <div>
                    <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">IMPORT RESULT</span>
                    <h3 className="text-xl font-light tracking-tighter mt-1">知识库处理结果</h3>
                  </div>
                  <ResultBox tone={ragResult.errors.length ? 'warn' : 'ok'}>
                    状态：{ragResult.status}；目标 Collection：{ragResult.collection_name || '-'}；已生成向量：{ragResult.chunks_embedded}。
                    {ragResult.errors.length > 0 && <pre className="mt-2 whitespace-pre-wrap">{ragResult.errors.slice(0, 8).join('\n')}</pre>}
                  </ResultBox>
                </div>
              </>
            ) : (
              <EmptyState icon={<BookOpen size={28} />} title="尚未扫描 RAG 知识库" description="点击“扫描统计”后会调用后端真实 RAG Import API，展示文档、分块、Embedding 统计。" />
            )}

            <div className="border border-neutral-200 bg-white p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">IMPORT HISTORY</span>
                  <h3 className="text-xl font-light tracking-tighter mt-1">导入历史</h3>
                </div>
                <button onClick={() => void loadRagHistory()} className="text-[10px] font-mono text-neutral-400 hover:text-black flex items-center gap-1">
                  <RefreshCw size={11} />
                  刷新历史
                </button>
              </div>

              {ragHistory.length === 0 ? (
                <EmptyState icon={<BookOpen size={24} />} title="暂无 RAG 导入历史" description="执行 dry-run 扫描或写入 Milvus 后，这里会展示后端持久化记录。" />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-neutral-200 text-left font-mono text-neutral-400">
                        <th className="py-2 pr-4">时间</th>
                        <th className="py-2 pr-4">模式</th>
                        <th className="py-2 pr-4">状态</th>
                        <th className="py-2 pr-4">文档 / Chunks</th>
                        <th className="py-2 pr-4">写入</th>
                        <th className="py-2 pr-4">路径</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ragHistory.map((record) => (
                        <tr key={record.id} className="border-b border-neutral-100">
                          <td className="py-2 pr-4 font-mono text-neutral-500">{new Date(record.created_at).toLocaleString()}</td>
                          <td className="py-2 pr-4 font-mono text-black">{record.dry_run ? 'DRY-RUN' : 'MILVUS'}</td>
                          <td className={`py-2 pr-4 font-mono ${record.status === 'success' || record.status === 'dry_run' ? 'text-emerald-700' : 'text-amber-700'}`}>{record.status}</td>
                          <td className="py-2 pr-4 font-mono text-neutral-600">{record.documents_found} / {record.chunks_created}</td>
                          <td className="py-2 pr-4 font-mono text-neutral-600">{record.chunks_inserted}</td>
                          <td className="py-2 pr-4 font-mono text-neutral-500 max-w-xs truncate" title={record.source_path}>{record.source_path}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

function TabButton({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button onClick={onClick} className={`py-3 border-b-2 transition-all whitespace-nowrap ${active ? 'border-black text-black font-bold' : 'border-transparent text-neutral-400 hover:text-black'}`}>
      {children}
    </button>
  );
}

function FieldLabel({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block space-y-2">
      <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-500">{label}</span>
      {children}
    </label>
  );
}

function SecretField({ label, value, configured, onChange }: { label: string; value: string; configured: boolean; onChange: (value: string) => void }) {
  return (
    <FieldLabel label={label}>
      <input
        type="password"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={configured ? '已配置，留空则不覆盖' : '未配置'}
        className="w-full bg-neutral-50 border border-neutral-200 p-3 text-xs font-mono focus:outline-none focus:border-black"
      />
    </FieldLabel>
  );
}

function ActionButton({ onClick, disabled, icon, children }: { onClick: () => void; disabled?: boolean; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <button onClick={onClick} disabled={disabled} className="border border-neutral-300 px-4 py-2 text-xs font-mono hover:border-black disabled:opacity-30 flex items-center justify-center gap-2">
      {icon}
      {children}
    </button>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-neutral-200 bg-white p-5">
      <div className="text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">{label}</div>
      <div className="mt-2 text-3xl font-bold tracking-tight text-black">{value}</div>
    </div>
  );
}

function ResultBox({ tone, children }: { tone: 'ok' | 'warn'; children: React.ReactNode }) {
  const cls = tone === 'ok'
    ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
    : 'border-amber-200 bg-amber-50 text-amber-800';
  return <div className={`border p-4 text-xs leading-relaxed ${cls}`}>{children}</div>;
}

function EmptyState({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return (
    <div className="border border-dashed border-neutral-300 bg-neutral-50 p-10 text-center space-y-3">
      <div className="mx-auto text-neutral-400 flex justify-center">{icon}</div>
      <h2 className="text-xl font-light tracking-tighter text-black">{title}</h2>
      <p className="text-sm text-neutral-500 font-light max-w-2xl mx-auto">{description}</p>
    </div>
  );
}
