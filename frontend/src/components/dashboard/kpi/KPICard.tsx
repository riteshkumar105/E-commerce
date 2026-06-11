/**
 * KPI Card Component
 * Reusable KPI card for displaying key performance indicators.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: string | number;
  change?: number;
  changeType?: 'percentage' | 'absolute';
  icon?: React.ReactNode;
  trend?: 'up' | 'down' | 'neutral';
  description?: string;
  sparklineData?: number[];
}

export const KPICard: React.FC<KPICardProps> = ({
  title,
  value,
  change,
  changeType = 'percentage',
  icon,
  trend,
  description,
  sparklineData = [10, 12, 8, 15, 11, 14, 13]
}) => {
  const formatChange = (val: number) => {
    if (changeType === 'percentage') {
      return `${val > 0 ? '+' : ''}${val}%`;
    }
    return `${val > 0 ? '+' : ''}${val}`;
  };

  const getTrendIcon = () => {
    if (trend === 'up') return <TrendingUp className="h-4 w-4" />;
    if (trend === 'down') return <TrendingDown className="h-4 w-4" />;
    return <Minus className="h-4 w-4" />;
  };

  const getTrendColor = () => {
    if (trend === 'up') return 'text-green-400';
    if (trend === 'down') return 'text-red-400';
    return 'text-gray-400';
  };

  const getSparklineColor = () => {
    if (trend === 'up') return '#22c55e';
    if (trend === 'down') return '#ef4444';
    return '#64748b';
  };

  const generateSparklinePath = () => {
    const width = 60;
    const height = 20;
    const max = Math.max(...sparklineData);
    const min = Math.min(...sparklineData);
    const range = max - min || 1;
    
    const points = sparklineData.map((value, index) => {
      const x = (index / (sparklineData.length - 1)) * width;
      const y = height - ((value - min) / range) * height;
      return `${x},${y}`;
    }).join(' ');

    return points;
  };

  return (
    <Card className="bg-white dark:bg-slate-800 border-gray-200 dark:border-slate-700">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-gray-700 dark:text-slate-300">{title}</CardTitle>
        {icon && <div className="text-gray-500 dark:text-slate-400">{icon}</div>}
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold text-gray-900 dark:text-white">{value}</div>
        {change !== undefined && (
          <div className="flex items-center justify-between mt-2">
            <div className="flex items-center space-x-2">
              <span className={`text-xs font-medium ${getTrendColor()}`}>
                {getTrendIcon()}
                {formatChange(change)}
              </span>
              {description && (
                <span className="text-xs text-gray-500 dark:text-slate-400">{description}</span>
              )}
            </div>
            <svg width="60" height="20" className="ml-2">
              <polyline
                points={generateSparklinePath()}
                fill="none"
                stroke={getSparklineColor()}
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
