import React from 'react';
import { useAuth } from '../auth/AuthProvider';
import { UserRole } from '../auth/authTypes';

interface RoleGateProps {
  allow: UserRole[];
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

export const RoleGate: React.FC<RoleGateProps> = ({ allow, children, fallback = null }) => {
  const auth = useAuth();
  if (!auth.user || !allow.includes(auth.user.role)) {
    return <>{fallback}</>;
  }
  return <>{children}</>;
};
