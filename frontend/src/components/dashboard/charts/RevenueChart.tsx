/**
 * Revenue Chart Component
 * Line chart for displaying revenue trends over time.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';

interface RevenueChartProps {
  data: Array<{
    name: string;
    revenue: number;
    target?: number;
  }>;
  title?: string;
}

export const RevenueChart: React.FC<RevenueChartProps> = ({ data, title = 'Revenue Trend' }) => {
  return (
    <Card className="bg-slate-800 border-slate-700">
      <CardHeader>
        <CardTitle className="text-slate-300">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="min-h-[200px]">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="name" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '#334155' }}
              itemStyle={{ color: '#e2e8f0' }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="revenue"
              stroke="#3b82f6"
              strokeWidth={2}
              name="Revenue"
            />
            {data[0]?.target && (
              <Line
                type="monotone"
                dataKey="target"
                stroke="#22c55e"
                strokeWidth={2}
                strokeDasharray="5 5"
                name="Target"
              />
            )}
          </LineChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
};
