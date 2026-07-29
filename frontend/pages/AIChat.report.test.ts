import assert from 'node:assert/strict';
import test from 'node:test';
import { createServer } from 'vite';

test('buildUniversalReportMarkdownV2 keeps real search reports below chat message limits', async () => {
  const vite = await createServer({
    appType: 'custom',
    server: { middlewareMode: true },
  });
  const { buildUniversalReportMarkdownV2 } = await vite.ssrLoadModule('/frontend/pages/AIChat.tsx');

  try {
    const longSnippet = '真实来源摘要'.repeat(600);
    const rows = Array.from({ length: 30 }, (_, index) => ({
      title: `热门游戏 ${index + 1}`,
      url: `https://example.com/game-${index + 1}`,
      source: 'example.com',
      snippet: longSnippet,
      credibility_score: 0.8,
    }));
    const result = {
      question: '当前最火的游戏',
      domain_intent: { domain: 'gaming', intent: 'trend_analysis', analysis_types: ['trend'], confidence: 0.9, routing_strategy: 'test' },
      workflow_template: { template_name: 'online_search_analysis' },
      selected_data_source: { source_id: 'hybrid_retrieval', connector_type: 'hybrid_retrieval' },
      data: { source_id: 'hybrid_retrieval', connector_type: 'hybrid_retrieval', query: '当前最火的游戏', row_count: rows.length },
      retrieval_summary: {
        status: 'completed',
        confidence: 0.82,
        sources: {
          online_search_auto: { source_id: 'online_search_auto', level: 'web_search', provider: 'baidu_qianfan', row_count: rows.length, credibility: 0.8, freshness: 0.9 },
        },
        failures: [],
      },
      analysis_results: [{ skill_name: 'source_grounded_summary', summary: { top_titles: rows.map((row) => row.title) }, evidence: {}, warnings: [] }],
      chart: { kind: 'source_list', data: rows },
      citations: rows,
      report: {
        title: '在线搜索数据分析报告',
        summary: '基于真实在线搜索结果生成。',
        sections: [
          { heading: '来源引用', body: rows.map((row) => `- [${row.title}](${row.url}) 摘要：${row.snippet}`).join('\n') },
        ],
      },
      trace: { workflow_name: 'online_search_analysis', steps: [{ name: 'domain.route', status: 'success', metadata: {} }] },
    };

    const markdown = buildUniversalReportMarkdownV2(result);

    assert.equal(markdown.includes('https://example.com/game-1'), true);
    assert.equal(markdown.length < 50000, true);
  } finally {
    await vite.close();
  }
});
