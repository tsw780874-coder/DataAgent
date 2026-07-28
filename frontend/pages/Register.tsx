import React, { useState } from 'react';
import { ArrowRight, Lock, Mail, User } from 'lucide-react';
import { useAuth } from '../auth/AuthProvider';
import { PageView } from '../types';

interface RegisterProps {
  onNavigate: (view: PageView) => void;
}

export const Register: React.FC<RegisterProps> = ({ onNavigate }) => {
  const auth = useAuth();
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSuccess(null);

    if (password !== confirmPassword) {
      setError('两次输入的密码不一致。');
      return;
    }

    setIsSubmitting(true);
    try {
      await auth.register({
        username,
        email,
        password,
        confirm_password: confirmPassword,
      });
      setSuccess('注册请求已提交，请返回登录。');
    } catch (err) {
      console.error('Register failed:', err);
      setError('注册失败：认证接口不可用或请求未通过校验。请确认后端 /api/v1/auth/register 已接入。');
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
          <span>用户账户注册</span>
          <span>// Personal Workspace</span>
        </div>
      </div>

      <div className="max-w-md w-full mx-auto my-auto py-8">
        <div className="mb-8 space-y-2">
          <span className="text-[10px] font-mono uppercase tracking-[0.3em] text-neutral-400">CREATE USER ACCOUNT</span>
          <h1 className="text-3xl font-light tracking-tighter text-black">注册数据分析账户.</h1>
          <p className="text-xs text-neutral-500 font-light">
            创建个人用户账户。所属企业、套餐和许可信息不在注册页采集，应由后端用户系统或管理员配置。
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">Username</label>
            <div className="relative">
              <input
                type="text"
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-2.5 text-sm text-black focus:outline-none focus:border-black font-mono"
                placeholder="your_username"
              />
              <User size={16} className="absolute right-3.5 top-3 text-neutral-400" />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">Email</label>
            <div className="relative">
              <input
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-2.5 text-sm text-black focus:outline-none focus:border-black font-mono"
                placeholder="name@example.com"
              />
              <Mail size={16} className="absolute right-3.5 top-3 text-neutral-400" />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">Password</label>
            <div className="relative">
              <input
                type="password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-2.5 text-sm text-black focus:outline-none focus:border-black font-mono"
                placeholder="至少 8 位字符"
              />
              <Lock size={16} className="absolute right-3.5 top-3 text-neutral-400" />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase tracking-widest text-neutral-600 block">Confirm Password</label>
            <div className="relative">
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                className="w-full bg-neutral-50 border border-neutral-200 px-4 py-2.5 text-sm text-black focus:outline-none focus:border-black font-mono"
                placeholder="再次输入密码"
              />
              <Lock size={16} className="absolute right-3.5 top-3 text-neutral-400" />
            </div>
          </div>

          {error && <div className="border border-red-200 bg-red-50 p-3 text-xs text-red-700 font-light">{error}</div>}
          {success && <div className="border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-700 font-light">{success}</div>}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full bg-black text-white py-3.5 text-xs uppercase tracking-[0.2em] font-mono hover:bg-neutral-800 disabled:opacity-40 transition-colors flex items-center justify-center space-x-3 mt-4"
          >
            <span>{isSubmitting ? '提交中...' : '注册'}</span>
            <ArrowRight size={14} />
          </button>
        </form>

        <div className="mt-6 text-center text-xs text-neutral-500 font-light">
          已有账户？{' '}
          <button onClick={() => onNavigate('login')} className="text-black font-medium underline">
            返回登录
          </button>
        </div>
      </div>

      <div className="flex justify-between items-center text-[10px] font-mono text-neutral-400">
        <span>注册数据必须提交至真实 Auth API</span>
        <span>禁止前端创建模拟用户</span>
      </div>
    </div>
  );
};
