import React from 'react';
import { motion } from 'framer-motion';
import { ArrowRight } from 'lucide-react';
import { PageView } from '../types';

interface LandingProps {
  onNavigate: (view: PageView) => void;
}

export const Landing: React.FC<LandingProps> = ({ onNavigate }) => {
  const coreEntries: { num: string; title: string; desc: string; view: PageView }[] = [
    {
      num: '01',
      title: '分析工作台',
      desc: '集中查看分析任务、数据源状态、最近报告与可复用洞察。',
      view: 'workspace'
    },
    {
      num: '02',
      title: '数据分析工作区',
      desc: '通过自然语言提问，由 Agent 完成规划、查询、分析、图表和报告生成。',
      view: 'chat'
    },
    {
      num: '03',
      title: '数据目录',
      desc: '查看企业数据源、Schema、字段解释、指标口径和业务规则。',
      view: 'data'
    },
    {
      num: '04',
      title: '报告与洞察',
      desc: '沉淀历史分析报告、核心洞察、图表结果，并支持继续追问和复用。',
      view: 'analytics'
    },
    {
      num: '05',
      title: '管理员控制台',
      desc: '管理 Agent、Workflow、Tool Registry、知识库、Trace 与权限安全。',
      view: 'admin'
    },
    {
      num: '06',
      title: '系统设置',
      desc: '配置模型网关、默认语言、安全策略和企业级运行参数。',
      view: 'settings'
    }
  ];

  return (
    <div className="bg-white text-black min-h-screen font-sans selection:bg-black selection:text-white">
      <section className="min-h-screen flex flex-col justify-between px-8 md:px-20 py-16 border-b border-neutral-100">
        <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">
          <span>MULTI-SOURCE DATA ANALYTICS AGENT</span>
          <span className="hidden sm:inline">通用数据分析智能体 // 企业级分析闭环</span>
        </div>

        <div className="my-auto grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_420px] items-center gap-16 py-12">
          <div className="max-w-4xl">
            <motion.h1
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
              className="text-[60px] sm:text-[88px] md:text-[110px] font-bold leading-[0.88] tracking-tighter text-black select-none"
            >
              多源数据分析.<br />
              <span className="font-light text-neutral-300">智能体</span>
            </motion.h1>

            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.8, delay: 0.3 }}
              className="mt-8 text-base md:text-xl font-light tracking-tight text-neutral-600 max-w-2xl leading-relaxed"
            >
              面向企业业务人员，通过自然语言完成数据查询、洞察发现、图表生成与结构化报告沉淀，聚焦核心诉求：
              <span className="italic font-normal text-black underline decoration-neutral-200 underline-offset-4">
                可验证的数据分析结论。
              </span>
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.5 }}
              className="mt-12 flex flex-wrap items-center gap-6"
            >
              <button
                onClick={() => onNavigate('workspace')}
                className="bg-black text-white px-8 py-4 text-[10px] uppercase tracking-[0.2em] font-mono hover:bg-neutral-800 transition-colors flex items-center space-x-3"
              >
                <span>进入分析工作台</span>
                <ArrowRight size={14} />
              </button>
              <button
                onClick={() => onNavigate('chat')}
                className="border border-black text-black px-8 py-4 text-[10px] uppercase tracking-[0.2em] font-mono hover:bg-black hover:text-white transition-all"
              >
                新建数据分析
              </button>
              <button
                onClick={() => onNavigate('login')}
                className="text-[10px] uppercase tracking-[0.3em] font-mono text-neutral-400 hover:text-black transition-colors"
              >
                企业账号登录 →
              </button>
            </motion.div>
          </div>

          <motion.aside
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.65, ease: [0.16, 1, 0.3, 1] }}
            className="hidden xl:block justify-self-end w-full max-w-[420px]"
            aria-label="Data analysis preview"
          >
            <div className="border border-neutral-200 bg-white/80 p-6 shadow-[0_24px_80px_rgba(0,0,0,0.04)] backdrop-blur-sm">
              <div className="flex items-start justify-between border-b border-neutral-100 pb-4">
                <div>
                  <p className="text-[10px] font-mono uppercase tracking-[0.28em] text-neutral-400">
                    DATA ANALYSIS PREVIEW
                  </p>
                  <h2 className="mt-2 text-2xl font-light tracking-tighter text-black">
                    Enterprise Sales Signal
                  </h2>
                </div>
                <div className="h-2 w-2 rounded-full bg-black" />
              </div>

              <div className="mt-6 grid grid-cols-[44px_1fr] gap-4">
                <div className="flex flex-col justify-between py-1 text-[10px] font-mono text-neutral-300">
                  <span>92%</span>
                  <span>64%</span>
                  <span>31%</span>
                </div>
                <div className="relative h-36 border border-neutral-100 bg-[linear-gradient(to_right,#f5f5f5_1px,transparent_1px),linear-gradient(to_bottom,#f5f5f5_1px,transparent_1px)] bg-[size:42px_42px]">
                  <svg viewBox="0 0 320 144" className="absolute inset-0 h-full w-full" role="img" aria-label="Revenue trend line">
                    <path
                      d="M8 106 C42 96 54 64 88 72 C122 80 132 34 166 42 C198 50 202 88 236 82 C268 76 286 54 312 36"
                      fill="none"
                      stroke="#d4d4d4"
                      strokeWidth="9"
                      strokeLinecap="round"
                      opacity="0.28"
                    />
                    <path
                      d="M8 106 C42 96 54 64 88 72 C122 80 132 34 166 42 C198 50 202 88 236 82 C268 76 286 54 312 36"
                      fill="none"
                      stroke="#111111"
                      strokeWidth="3"
                      strokeLinecap="round"
                    />
                    <circle cx="166" cy="42" r="4" fill="#111111" />
                    <circle cx="312" cy="36" r="4" fill="#111111" />
                  </svg>
                  <div className="absolute bottom-3 left-3 text-[10px] font-mono uppercase tracking-[0.2em] text-neutral-400">
                    Revenue Trend
                  </div>
                </div>
              </div>

              <div className="mt-6 grid grid-cols-2 gap-px bg-neutral-100 text-[10px] font-mono uppercase tracking-[0.16em]">
                {[
                  ['Schema Parsed', '128 tables'],
                  ['SQL Confidence', '96.8%'],
                  ['Anomaly Signals', '07'],
                  ['Trace Steps', '14'],
                ].map(([label, value]) => (
                  <div key={label} className="bg-white p-4">
                    <p className="text-neutral-400">{label}</p>
                    <p className="mt-2 text-sm tracking-tight text-black">{value}</p>
                  </div>
                ))}
              </div>

              <div className="mt-5 flex flex-wrap gap-2">
                {['PostgreSQL', 'DuckDB', 'Redis'].map((source) => (
                  <span
                    key={source}
                    className="border border-neutral-200 px-3 py-2 text-[10px] font-mono uppercase tracking-[0.18em] text-neutral-500"
                  >
                    {source}
                  </span>
                ))}
              </div>
            </div>
          </motion.aside>
        </div>

        <div className="flex justify-between items-end text-[10px] text-neutral-400 font-mono tracking-widest">
          <div>[向下滚动查看分析闭环架构]</div>
          <div>Agent Trace: Ready // Data Source Health: 99.99%</div>
        </div>
      </section>

      <section className="min-h-screen border-b border-neutral-100">
        <div className="p-8 md:p-16 border-b border-neutral-100 flex justify-between items-end">
          <div>
            <span className="text-xs font-mono uppercase tracking-[0.2em] text-neutral-400">01 // 用户分析闭环</span>
            <h2 className="text-4xl md:text-5xl font-light tracking-tighter mt-2">核心页面架构.</h2>
          </div>
          <span className="text-xs font-mono text-neutral-400 hidden sm:inline">[点击模块进入对应工作区]</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-neutral-100 border-b border-neutral-100">
          {coreEntries.map((item) => (
            <div
              key={item.num}
              onClick={() => onNavigate(item.view)}
              className="cursor-pointer border-b border-neutral-100 p-10 md:p-12 flex flex-col justify-between hover:bg-neutral-50 transition-colors group min-h-[300px]"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-neutral-400">{item.num}</span>
                <span className="text-[10px] font-mono uppercase tracking-widest text-neutral-300 group-hover:text-black transition-colors">
                  [进入]
                </span>
              </div>

              <div className="my-8">
                <h3 className="text-2xl md:text-3xl font-light tracking-tighter text-black group-hover:italic transition-all">
                  {item.title}
                </h3>
                <p className="text-xs font-light text-neutral-500 mt-3 leading-relaxed">
                  {item.desc}
                </p>
              </div>

              <div className="flex items-center justify-between text-xs font-mono text-black pt-4 border-t border-neutral-100 group-hover:border-neutral-300 transition-colors">
                <span>启动模块</span>
                <ArrowRight size={16} className="opacity-0 group-hover:opacity-100 -translate-x-2 group-hover:translate-x-0 transition-all duration-300" />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="py-40 px-8 md:px-20 max-w-6xl mx-auto border-b border-neutral-100">
        <span className="text-xs font-mono uppercase tracking-[0.3em] text-neutral-400 block mb-8">
          [ Universal Data Analyst Agent ]
        </span>
        <p className="text-2xl md:text-4xl font-light leading-snug tracking-tighter text-neutral-900">
          UDIA 的核心不是通用聊天，而是企业数据分析闭环：提出问题、Agent 规划、数据查询、统计分析、图表生成、报告沉淀和复用。
          <span className="italic font-normal text-black underline decoration-neutral-200">
            每一次回答都应该能追溯数据来源、执行步骤与分析依据。
          </span>
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-12 mt-24 pt-12 border-t border-neutral-200">
          <div>
            <h4 className="text-xs font-mono uppercase tracking-widest font-bold text-black mb-3">Semantic First</h4>
            <p className="text-xs text-neutral-500 leading-relaxed font-light">
              指标定义、字段映射和业务规则作为 Text-to-SQL 前置上下文，减少口径错误。
            </p>
          </div>
          <div>
            <h4 className="text-xs font-mono uppercase tracking-widest font-bold text-black mb-3">Traceable Analysis</h4>
            <p className="text-xs text-neutral-500 leading-relaxed font-light">
              保留 Agent 计划、SQL、Tool 调用、模型调用、Token、耗时和报告生成路径。
            </p>
          </div>
          <div>
            <h4 className="text-xs font-mono uppercase tracking-widest font-bold text-black mb-3">Reusable Reports</h4>
            <p className="text-xs text-neutral-500 leading-relaxed font-light">
              将一次性问答沉淀为可下载、可追问、可复用的企业分析资产。
            </p>
          </div>
        </div>
      </section>

      <footer className="py-12 px-8 md:px-20 flex flex-col md:flex-row items-center justify-between text-xs text-neutral-400 font-mono space-y-4 md:space-y-0">
        <div>© 2026 UNIVERSAL DATA ANALYST AGENT (UDIA). 保留所有权利。</div>
        <div className="flex space-x-8">
          <button onClick={() => onNavigate('data')} className="hover:text-black">数据目录</button>
          <button onClick={() => onNavigate('analytics')} className="hover:text-black">报告与洞察</button>
          <button onClick={() => onNavigate('admin')} className="hover:text-black">管理员控制台</button>
        </div>
      </footer>
    </div>
  );
};
