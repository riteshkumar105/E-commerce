/**
 * Demand Forecasting Page
 * Demand forecasting with ML predictions and confidence intervals.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { ForecastChart } from '../../components/dashboard/charts/ForecastChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { BarChart3, Target, TrendingUp, AlertTriangle, Download } from 'lucide-react';

const forecastDataByRange: Record<string, Array<{ name: string; forecast: number; lower?: number; upper?: number; actual?: number }>> = {
  '7 days': [
    { name: 'Day 1', forecast: 180, lower: 170, upper: 190, actual: 175 },
    { name: 'Day 2', forecast: 185, lower: 175, upper: 195, actual: 188 },
    { name: 'Day 3', forecast: 190, lower: 180, upper: 200, actual: undefined },
    { name: 'Day 4', forecast: 195, lower: 185, upper: 205, actual: undefined },
    { name: 'Day 5', forecast: 200, lower: 190, upper: 210, actual: undefined },
    { name: 'Day 6', forecast: 205, lower: 195, upper: 215, actual: undefined },
    { name: 'Day 7', forecast: 210, lower: 200, upper: 220, actual: undefined },
  ],
  '30 days': [
    { name: 'Week 1', forecast: 1200, lower: 1100, upper: 1300, actual: 1150 },
    { name: 'Week 2', forecast: 1250, lower: 1150, upper: 1350, actual: 1280 },
    { name: 'Week 3', forecast: 1300, lower: 1200, upper: 1400, actual: undefined },
    { name: 'Week 4', forecast: 1350, lower: 1250, upper: 1450, actual: undefined },
  ],
  '90 days': [
    { name: 'Month 1', forecast: 4800, lower: 4500, upper: 5100, actual: 4650 },
    { name: 'Month 2', forecast: 5000, lower: 4700, upper: 5300, actual: undefined },
    { name: 'Month 3', forecast: 5200, lower: 4900, upper: 5500, actual: undefined },
  ],
  '1 Year': [
    { name: 'Q1', forecast: 14500, lower: 13500, upper: 15500, actual: 14200 },
    { name: 'Q2', forecast: 15000, lower: 14000, upper: 16000, actual: undefined },
    { name: 'Q3', forecast: 15500, lower: 14500, upper: 16500, actual: undefined },
    { name: 'Q4', forecast: 16000, lower: 15000, upper: 17000, actual: undefined },
  ],
};

const stockAlertsByRange: Record<string, Array<{ product: string; category: string; currentStock: number; forecastedDemand: number; status: string }>> = {
  '7 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 45, forecastedDemand: 280, status: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 12, forecastedDemand: 95, status: 'Critical' },
  ],
  '30 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 45, forecastedDemand: 280, status: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 12, forecastedDemand: 95, status: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 78, forecastedDemand: 156, status: 'Warning' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 89, forecastedDemand: 145, status: 'Warning' },
    { product: 'Laptop Stand', category: 'Electronics', currentStock: 156, forecastedDemand: 178, status: 'Warning' },
  ],
  '90 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 45, forecastedDemand: 840, status: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 12, forecastedDemand: 285, status: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 78, forecastedDemand: 468, status: 'Critical' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 89, forecastedDemand: 435, status: 'Warning' },
    { product: 'Laptop Stand', category: 'Electronics', currentStock: 156, forecastedDemand: 534, status: 'Warning' },
  ],
  '1 Year': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 45, forecastedDemand: 3360, status: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 12, forecastedDemand: 1140, status: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 78, forecastedDemand: 1872, status: 'Critical' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 89, forecastedDemand: 1740, status: 'Warning' },
    { product: 'Laptop Stand', category: 'Electronics', currentStock: 156, forecastedDemand: 2136, status: 'Warning' },
  ],
};

const kpiDataByRange: Record<string, { accuracy: string; demand: string; confidence: string; variance: string; accuracyChange: number; demandChange: number; confidenceChange: number; varianceChange: number }> = {
  '7 days': { accuracy: '94.2%', demand: '1,450', confidence: '87.5%', variance: '5.8%', accuracyChange: 2.1, demandChange: 8.5, confidenceChange: 1.3, varianceChange: -1.2 },
  '30 days': { accuracy: '94.2%', demand: '5,100', confidence: '87.5%', variance: '5.8%', accuracyChange: 2.1, demandChange: 8.5, confidenceChange: 1.3, varianceChange: -1.2 },
  '90 days': { accuracy: '94.2%', demand: '15,000', confidence: '87.5%', variance: '5.8%', accuracyChange: 2.1, demandChange: 8.5, confidenceChange: 1.3, varianceChange: -1.2 },
  '1 Year': { accuracy: '94.2%', demand: '61,000', confidence: '87.5%', variance: '5.8%', accuracyChange: 2.1, demandChange: 8.5, confidenceChange: 1.3, varianceChange: -1.2 },
};

export const DemandForecasting: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentForecastData = forecastDataByRange[dateRange] || forecastDataByRange['30 days'];
  const currentStockAlerts = stockAlertsByRange[dateRange] || stockAlertsByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Product', 'Category', 'Current Stock', 'Forecasted Demand', 'Status'],
      ...currentStockAlerts.map(a => [a.product, a.category, a.currentStock, a.forecastedDemand, a.status])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `demand_forecasting_${dateRange.replace(' ', '_')}.csv`;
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
            <Skeleton className="h-80 rounded-lg" />
            <Skeleton className="h-96 rounded-lg" />
          </>
        ) : (
          <>        
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Demand Forecasting</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">ML-powered demand predictions with confidence intervals</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Forecast Accuracy"
            value={currentKpiData.accuracy}
            change={currentKpiData.accuracyChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Target className="h-5 w-5" />}
          />
          <KPICard
            title="Predicted Demand"
            value={currentKpiData.demand}
            change={currentKpiData.demandChange}
            trend="up"
            description={`next ${dateRange}`}
            icon={<BarChart3 className="h-5 w-5" />}
          />
          <KPICard
            title="Confidence Score"
            value={currentKpiData.confidence}
            change={currentKpiData.confidenceChange}
            trend="up"
            description="average"
            icon={<TrendingUp className="h-5 w-5" />}
          />
          <KPICard
            title="Forecast Variance"
            value={currentKpiData.variance}
            change={currentKpiData.varianceChange}
            trend={currentKpiData.varianceChange >= 0 ? 'up' : 'down'}
            description="vs target"
            icon={<AlertTriangle className="h-5 w-5" />}
          />
        </div>

        {/* Forecast Chart */}
        <ForecastChart data={currentForecastData} title={`Demand Forecast (${dateRange})`} />

        {/* Stock Alert Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Stock Alerts</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Products requiring immediate attention based on forecast</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Product</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Category</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Current Stock</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Forecasted Demand</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Status</th>
                </tr>
              </thead>
              <tbody>
                {currentStockAlerts.map((alert) => (
                  <tr key={alert.product} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{alert.product}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{alert.category}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white">{alert.currentStock}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{alert.forecastedDemand}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        alert.status === 'Critical' ? 'bg-red-600/20 text-red-600 dark:text-red-400' : 'bg-amber-600/20 text-amber-600 dark:text-amber-400'
                      }`}>
                        {alert.status}
                      </span>
                    </td>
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
