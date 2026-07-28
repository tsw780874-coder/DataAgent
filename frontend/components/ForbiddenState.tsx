import React from 'react';
import { ShieldAlert } from 'lucide-react';

interface ForbiddenStateProps {
  onBack?: () => void;
}

export const ForbiddenState: React.FC<ForbiddenStateProps> = ({ onBack }) => (
  <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center bg-white p-8 text-black">
    <div className="max-w-lg text-center space-y-5 border border-neutral-200 p-10">
      <ShieldAlert size={32} className="mx-auto text-black" />
      <div>
        <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">FORBIDDEN</span>
        <h1 className="mt-2 text-3xl font-light tracking-tighter">无权限访问该页面</h1>
        <p className="mt-3 text-sm text-neutral-500 font-light leading-relaxed">
          当前账号没有访问管理员控制台、Agent 管理、Workflow、Tool、模型、用户或系统日志等平台级能力的权限。
        </p>
      </div>
      {onBack && (
        <button
          onClick={onBack}
          className="bg-black text-white px-6 py-3 text-[10px] font-mono uppercase tracking-[0.2em] hover:bg-neutral-800 transition-colors"
        >
          返回分析工作台
        </button>
      )}
    </div>
  </div>
);
