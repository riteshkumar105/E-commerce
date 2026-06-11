/**
 * Forecast Chart Component
 * Line chart for displaying demand forecasts with confidence intervals.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, Area, AreaChart } from 'recharts';

interface ForecastChartProps {
  data: Array<{
    name: string;
    forecast: number;
    lower?: number;
    upper?: number;
    actual?: number;
  }>;
  title?: string;
}

export const ForecastChart: React.FC<ForecastChartProps> = ({ data, title = 'Demand Forecast' }) => {
  return (
    <Card className="bg-slate-800 border-slate-700">
      <CardHeader>
        <CardTitle className="text-slate-300">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="min-h-[200px]">
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="name" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '#334155' }}
              itemStyle={{ color: '#e2e8f0' }}
            />
            <Legend />
            {data[0]?.lower && data[0]?.upper && (
              <Area
                type="monotone"
                dataKey="upper"
                stackId="1"
                stroke="#3b82f6"
                fill="#3b82f6"
                fillOpacity={0.1}
                name="Upper Bound"
              />
            )}
            {data[0]?.lower && data[0]?.upper && (
              <Area
                type="monotone"
                dataKey="lower"
                stackId="2"
                stroke="#3b82f6"
                fill="#3b82f6"
                fillOpacity={0.1}
                name="Lower Bound"
              />
            )}
            <Line
              type="monotone"
              dataKey="forecast"
              stroke="#3b82f6"
              strokeWidth={2}
              name="Forecast"
            />
            {data[0]?.actual && (
              <Line
                type="monotone"
                dataKey="actual"
                stroke="#22c55e"
                strokeWidth={2}
                name="Actual"
              />
            )}
          </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
};
