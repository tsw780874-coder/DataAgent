import React from 'react';
import { PageView } from '../types';
import { useAuth } from '../auth/AuthProvider';
import { canAccessView } from '../auth/permissions';
import { ForbiddenState } from './ForbiddenState';

interface ProtectedViewProps {
  view: PageView;
  children: React.ReactNode;
  onLoginRequired: () => void;
  onForbiddenBack?: () => void;
}

export const ProtectedView: React.FC<ProtectedViewProps> = ({
  view,
  children,
  onLoginRequired,
  onForbiddenBack,
}) => {
  const auth = useAuth();

  if (auth.status === 'checking') {
    return (
      <div className="min-h-[calc(100vh-3.5rem)] flex items-center justify-center text-xs font-mono text-neutral-400">
        正在校验登录状态...
      </div>
    );
  }

  if (!auth.isAuthenticated) {
    onLoginRequired();
    return null;
  }

  if (!canAccessView(view, auth.user?.role)) {
    return <ForbiddenState onBack={onForbiddenBack} />;
  }

  return <>{children}</>;
};
