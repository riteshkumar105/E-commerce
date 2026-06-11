import React from 'react';

interface BadgeProps {
  children: React.ReactNode;
  className?: string;
  variant?: 'default' | 'secondary' | 'success' | 'warning' | 'danger';
}

export const Badge: React.FC<BadgeProps> = ({ children, className = '', variant = 'default' }) => {
  const variantClasses = {
    default: 'bg-blue-600 text-white hover:bg-blue-700',
    secondary: 'bg-slate-700 text-slate-200 hover:bg-slate-600',
    success: 'bg-green-600 text-white hover:bg-green-700',
    warning: 'bg-amber-600 text-white hover:bg-amber-700',
    danger: 'bg-red-600 text-white hover:bg-red-700'
  };

  return <span className={`inline-flex items-center rounded-full border border-transparent px-2.5 py-0.5 text-xs font-semibold transition-colors ${variantClasses[variant]} ${className}`}>{children}</span>;
};
