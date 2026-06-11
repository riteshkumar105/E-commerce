/**
 * AI Explainability Page
 * AI model explainability and transparency dashboard.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { SHAPChart } from '../../components/explainability/SHAPChart';
import { ExplainCard } from '../../components/explainability/ExplainCard';
import { ModelConfidence } from '../../components/explainability/ModelConfidence';
import { TrustScore } from '../../components/explainability/TrustScore';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { Brain, Shield, Target, TrendingUp, Download } from 'lucide-react';

const auditLogByRange: Record<string, Array<{ id: string; model: string; action: string; timestamp: string; user: string; confidence: number }>> = {
  '7 days': [
    { id: 'LOG-001', model: 'Demand Forecast', action: 'Prediction', timestamp: '2024-05-15 14:32:00', user: 'System', confidence: 0.92 },
    { id: 'LOG-002', model: 'Churn Prediction', action: 'Explanation', timestamp: '2024-05-15 14:28:00', user: 'Admin', confidence: 0.85 },
    { id: 'LOG-003', model: 'Product Recommendation', action: 'Prediction', timestamp: '2024-05-15 14:15:00', user: 'System', confidence: 0.88 },
  ],
  '30 days': [
    { id: 'LOG-001', model: 'Demand Forecast', action: 'Prediction', timestamp: '2024-05-15 14:32:00', user: 'System', confidence: 0.92 },
    { id: 'LOG-002', model: 'Churn Prediction', action: 'Explanation', timestamp: '2024-05-15 14:28:00', user: 'Admin', confidence: 0.85 },
    { id: 'LOG-003', model: 'Product Recommendation', action: 'Prediction', timestamp: '2024-05-15 14:15:00', user: 'System', confidence: 0.88 },
    { id: 'LOG-004', model: 'Demand Forecast', action: 'Training', timestamp: '2024-05-15 13:45:00', user: 'Admin', confidence: 0.90 },
    { id: 'LOG-005', model: 'Price Optimization', action: 'Explanation', timestamp: '2024-05-15 13:30:00', user: 'Analyst', confidence: 0.82 },
  ],
  '90 days': [
    { id: 'LOG-001', model: 'Demand Forecast', action: 'Prediction', timestamp: '2024-05-15 14:32:00', user: 'System', confidence: 0.92 },
    { id: 'LOG-002', model: 'Churn Prediction', action: 'Explanation', timestamp: '2024-05-15 14:28:00', user: 'Admin', confidence: 0.85 },
    { id: 'LOG-003', model: 'Product Recommendation', action: 'Prediction', timestamp: '2024-05-15 14:15:00', user: 'System', confidence: 0.88 },
    { id: 'LOG-004', model: 'Demand Forecast', action: 'Training', timestamp: '2024-05-15 13:45:00', user: 'Admin', confidence: 0.90 },
    { id: 'LOG-005', model: 'Price Optimization', action: 'Explanation', timestamp: '2024-05-15 13:30:00', user: 'Analyst', confidence: 0.82 },
    { id: 'LOG-006', model: 'Churn Prediction', action: 'Prediction', timestamp: '2024-05-14 16:20:00', user: 'System', confidence: 0.87 },
    { id: 'LOG-007', model: 'Demand Forecast', action: 'Explanation', timestamp: '2024-05-14 15:45:00', user: 'Admin', confidence: 0.91 },
  ],
  '1 Year': [
    { id: 'LOG-001', model: 'Demand Forecast', action: 'Prediction', timestamp: '2024-05-15 14:32:00', user: 'System', confidence: 0.92 },
    { id: 'LOG-002', model: 'Churn Prediction', action: 'Explanation', timestamp: '2024-05-15 14:28:00', user: 'Admin', confidence: 0.85 },
    { id: 'LOG-003', model: 'Product Recommendation', action: 'Prediction', timestamp: '2024-05-15 14:15:00', user: 'System', confidence: 0.88 },
    { id: 'LOG-004', model: 'Demand Forecast', action: 'Training', timestamp: '2024-05-15 13:45:00', user: 'Admin', confidence: 0.90 },
    { id: 'LOG-005', model: 'Price Optimization', action: 'Explanation', timestamp: '2024-05-15 13:30:00', user: 'Analyst', confidence: 0.82 },
    { id: 'LOG-006', model: 'Churn Prediction', action: 'Prediction', timestamp: '2024-05-14 16:20:00', user: 'System', confidence: 0.87 },
    { id: 'LOG-007', model: 'Demand Forecast', action: 'Explanation', timestamp: '2024-05-14 15:45:00', user: 'Admin', confidence: 0.91 },
    { id: 'LOG-008', model: 'Product Recommendation', action: 'Training', timestamp: '2024-05-13 12:00:00', user: 'Admin', confidence: 0.89 },
    { id: 'LOG-009', model: 'Price Optimization', action: 'Prediction', timestamp: '2024-05-12 10:30:00', user: 'System', confidence: 0.84 },
    { id: 'LOG-010', model: 'Demand Forecast', action: 'Explanation', timestamp: '2024-05-11 09:15:00', user: 'Analyst', confidence: 0.86 },
  ],
};

const kpiDataByRange: Record<string, { models: string; confidence: string; explanations: string; trust: string; modelsChange: number; confidenceChange: number; explanationsChange: number; trustChange: number }> = {
  '7 days': { models: '12', confidence: '87.5%', explanations: '5,140', trust: '82.3', modelsChange: 2, confidenceChange: 1.3, explanationsChange: 8.5, trustChange: 3.2 },
  '30 days': { models: '12', confidence: '87.5%', explanations: '15,420', trust: '82.3', modelsChange: 2, confidenceChange: 1.3, explanationsChange: 8.5, trustChange: 3.2 },
  '90 days': { models: '12', confidence: '87.5%', explanations: '46,260', trust: '82.3', modelsChange: 2, confidenceChange: 1.3, explanationsChange: 8.5, trustChange: 3.2 },
  '1 Year': { models: '12', confidence: '87.5%', explanations: '185,040', trust: '82.3', modelsChange: 2, confidenceChange: 1.3, explanationsChange: 8.5, trustChange: 3.2 },
};

export const AIExplainability: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentAuditLog = auditLogByRange[dateRange] || auditLogByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Log ID', 'Model', 'Action', 'Timestamp', 'User', 'Confidence'],
      ...currentAuditLog.map(l => [l.id, l.model, l.action, l.timestamp, l.user, (l.confidence * 100).toFixed(1) + '%'])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ai_explainability_${dateRange.replace(' ', '_')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {isLoading ? (
          <>
            <div className="space-y-2">
              <Skeleton className="h-8 w-48" />
              <Skeleton className="h-4 w-64" />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700 p-6 space-y-4">
                  <Skeleton className="h-4 w-24" />
                  <Skeleton className="h-8 w-32" />
                  <Skeleton className="h-4 w-16" />
                </div>
              ))}
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Skeleton className="h-80 rounded-lg" />
              <Skeleton className="h-80 rounded-lg" />
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Skeleton className="h-80 rounded-lg" />
              <Skeleton className="h-80 rounded-lg" />
            </div>
            <Skeleton className="h-96 rounded-lg" />
          </>
        ) : (
          <>        
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">AI Explainability</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Model transparency and explainability dashboard</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Models Explained"
            value={currentKpiData.models}
            change={currentKpiData.modelsChange}
            trend="up"
            description="active models"
            icon={<Brain className="h-5 w-5" />}
          />
          <KPICard
            title="Avg Confidence"
            value={currentKpiData.confidence}
            change={currentKpiData.confidenceChange}
            trend="up"
            description="model confidence"
            icon={<Shield className="h-5 w-5" />}
          />
          <KPICard
            title="Explanations Generated"
            value={currentKpiData.explanations}
            change={currentKpiData.explanationsChange}
            trend="up"
            description={`last ${dateRange}`}
            icon={<Target className="h-5 w-5" />}
          />
          <KPICard
            title="Trust Score"
            value={currentKpiData.trust}
            change={currentKpiData.trustChange}
            trend="up"
            description="overall trust"
            icon={<TrendingUp className="h-5 w-5" />}
          />
        </div>

        {/* Explainability Components */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ModelConfidence confidence={0.875} modelType="Demand Forecast" />
          <TrustScore
            confidence={0.875}
            explainability={0.85}
            modelAccuracy={0.82}
            dataQuality={0.88}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <SHAPChart
            explanation={{
              feature_importance: [
                { feature: 'Historical Sales', shap_value: 0.45, feature_value: 12500 },
                { feature: 'Seasonality', shap_value: 0.32, feature_value: 0.85 },
                { feature: 'Price', shap_value: -0.28, feature_value: 89.90 },
                { feature: 'Promotions', shap_value: 0.22, feature_value: 1 },
                { feature: 'Weather', shap_value: 0.15, feature_value: 0.72 },
              ],
              predicted_value: 0.875,
              base_value: 0.5
            }}
          />
          <ExplainCard
            explanation={{
              model_type: 'demand_forecast',
              method: 'shap',
              predicted_class: 'High Demand',
              score: 0.875,
              top_features: [
                { feature: 'Historical Sales', weight: 0.45, contribution: 'positive' },
                { feature: 'Seasonality', weight: 0.32, contribution: 'positive' },
                { feature: 'Price', weight: -0.28, contribution: 'negative' },
              ],
              textual_explanation: 'Model Type: demand_forecast\nPredicted: High Demand\nConfidence: 0.875'
            }}
          />
        </div>

        {/* Audit Log Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Model Audit Log</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Recent model predictions and explanations</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Log ID</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Model</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Action</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Timestamp</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">User</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Confidence</th>
                </tr>
              </thead>
              <tbody>
                {currentAuditLog.map((log) => (
                  <tr key={log.id} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{log.id}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{log.model}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{log.action}</td>
                    <td className="p-4 text-sm text-gray-500 dark:text-slate-400">{log.timestamp}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{log.user}</td>
                    <td className="p-4 text-sm text-green-600 dark:text-green-400 font-medium">{(log.confidence * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
};
