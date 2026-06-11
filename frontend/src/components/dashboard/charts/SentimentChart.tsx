/**
 * Sentiment Chart Component
 * Bar chart for displaying sentiment analysis results.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';

interface SentimentChartProps {
  data: Array<{
    name: string;
    positive: number;
    neutral: number;
    negative: number;
  }>;
  title?: string;
}

export const SentimentChart: React.FC<SentimentChartProps> = ({ data, title = 'Sentiment Analysis' }) => {
  return (
    <Card className="bg-slate-800 border-slate-700">
      <CardHeader>
        <CardTitle className="text-slate-300">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="min-h-[200px]">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="name" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '#334155' }}
              itemStyle={{ color: '#e2e8f0' }}
            />
            <Legend />
            <Bar dataKey="positive" fill="#22c55e" name="Positive" />
            <Bar dataKey="neutral" fill="#f59e0b" name="Neutral" />
            <Bar dataKey="negative" fill="#ef4444" name="Negative" />
          </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
};
