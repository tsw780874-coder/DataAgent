import React, { useState } from 'react';
import { ArrowRight, Lock, Mail } from 'lucide-react';
import { useAuth } from '../auth/AuthProvider';
import { PageView } from '../types';

interface LoginProps {
  onNavigate: (view: PageView) => void;
}

export const Login: React.FC<LoginProps> = ({ onNavigate }) => {
  const auth = useAuth();
  const [usernameOrEmail, setUsernameOrEmail] = useState('');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const user = await auth.login({ usernameOrEmail, password });
      onNavigate(user.role === 'ADMIN' ? 'admin' : 'workspace');
    } catch (err) {
      console.error('Login failed:', err);
      setError('登录失败：认证接口不可用或账号密码错误。请确认后端 /api/v1/auth/login 已接入。');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-white flex flex-col justify-between p-8 md:p-16 text-black font-sans">
      <div className="flex justify-between items-center text-xs font-mono">
        <button onClick={() => onNavigate('landing')} className="font-bold text-lg tracking-tighter">
          UDIA.
        </button>
        <div className="space-x-6 text-neutral-400">
          <span>用户账户登录</span>
          <span>// Auth Gateway</span>
        </div>
      </div>

      <div className="max-w-md w-full mx-auto my-auto py-12">
        <div className="mb-10 space-y-2">
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">USER ACCOUNT</span>
          <h1 className="text-4xl font-light tracking-tighter text-black">登录数据分析工作区.</h1>
          <p className="text-xs text-neutral-500 font-light">
            使用用户名或邮箱登录。前端不会创建演示用户，认证结果必须来自真实 Auth API。
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">
              Email / Username
            </label>
            <div className="relative">
              <input
                type="text"
                required
                value={usernameOrEmail}
                onChange={(event) => setUsernameOrEmail(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-3 text-sm text-black focus:outline-none focus:border-black transition-colors font-mono"
                placeholder="name@company.com 或 username"
              />
              <Mail size={16} className="absolute right-3.5 top-3.5 text-neutral-400" />
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">
                Password
              </label>
              <button
                type="button"
                onClick={() => alert('忘记密码需要后端 Auth API 支持。')}
                className="text-[10px] font-mono text-neutral-400 hover:text-black underline"
              >
                忘记密码？
              </button>
            </div>
            <div className="relative">
              <input
                type="password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-3 text-sm text-black focus:outline-none focus:border-black transition-colors font-mono"
                placeholder="请输入密码"
              />
              <Lock size={16} className="absolute right-3.5 top-3.5 text-neutral-400" />
            </div>
          </div>

          <div className="flex items-center justify-between text-xs text-neutral-600">
            <label className="flex items-center space-x-2 cursor-pointer">
              <input
                type="checkbox"
                checked={remember}
                onChange={(event) => setRemember(event.target.checked)}
                className="accent-black h-4 w-4"
              />
              <span className="font-light">保持登录状态</span>
            </label>
          </div>

          {error && (
            <div className="border border-red-200 bg-red-50 p-3 text-xs text-red-700 font-light">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full bg-black text-white py-3.5 text-xs uppercase tracking-[0.2em] font-mono hover:bg-neutral-800 disabled:opacity-40 transition-colors flex items-center justify-center space-x-3"
          >
            <span>{isSubmitting ? '登录中...' : '登录'}</span>
            <ArrowRight size={14} />
          </button>
        </form>

        <div className="mt-8 text-center text-xs text-neutral-500 font-light">
          还没有账户？{' '}
          <button
            onClick={() => onNavigate('register')}
            className="text-black font-medium underline"
          >
            注册用户账户
          </button>
        </div>
      </div>

      <div className="flex justify-between text-[10px] font-mono text-neutral-400 uppercase tracking-widest">
        <span>Auth API required</span>
        <span>No mock login</span>
      </div>
    </div>
  );
};
