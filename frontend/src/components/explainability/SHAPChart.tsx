/**
 * SHAPChart Component
 * Displays SHAP values visualization for model explainability.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface SHAPChartProps {
  explanation: {
    feature_importance: Array<{
      feature: string;
      shap_value: number;
      feature_value: number;
    }>;
    predicted_value: number;
    base_value: number;
  };
  title?: string;
}

export const SHAPChart: React.FC<SHAPChartProps> = ({ explanation, title = 'SHAP Values' }) => {
  const formatValue = (value: number) => {
    return value.toFixed(3);
  };

  // Prepare data for chart
  const chartData = explanation.feature_importance
    .slice(0, 10)
    .map(item => ({
      feature: item.feature,
      shapValue: item.shap_value,
      featureValue: item.feature_value
    }));

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">{title}</CardTitle>
          <Badge variant="secondary">SHAP</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div className="text-center p-2 bg-muted rounded">
            <div className="text-lg font-semibold">{formatValue(explanation.predicted_value)}</div>
            <div className="text-xs text-muted-foreground">Predicted Value</div>
          </div>
          <div className="text-center p-2 bg-muted rounded">
            <div className="text-lg font-semibold">{formatValue(explanation.base_value)}</div>
            <div className="text-xs text-muted-foreground">Base Value</div>
          </div>
        </div>

        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="horizontal">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" tickFormatter={formatValue} />
              <YAxis 
                type="category" 
                dataKey="feature" 
                width={100}
                tick={{ fontSize: 10 }}
              />
              <Tooltip 
                formatter={(value: number) => formatValue(value)}
                contentStyle={{ fontSize: '12px' }}
              />
              <Bar 
                dataKey="shapValue" 
                fill="#8884d8"
                name="SHAP Value"
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="text-xs text-muted-foreground">
          Positive values increase the prediction, negative values decrease it.
        </div>
      </CardContent>
    </Card>
  );
};
