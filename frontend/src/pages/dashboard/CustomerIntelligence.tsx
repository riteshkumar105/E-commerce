/**
 * Customer Intelligence Page
 * Customer segmentation and intelligence analytics.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { SegmentationChart } from '../../components/dashboard/charts/SegmentationChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { Users, Target, TrendingUp, Clock, Download } from 'lucide-react';

const segmentDataByRange: Record<string, Array<{ name: string; value: number; color: string }>> = {
  '7 days': [
    { name: 'High Value', value: 32, color: '#3b82f6' },
    { name: 'Medium Value', value: 42, color: '#22c55e' },
    { name: 'Low Value', value: 16, color: '#f59e0b' },
    { name: 'Churn Risk', value: 10, color: '#ef4444' },
  ],
  '30 days': [
    { name: 'High Value', value: 35, color: '#3b82f6' },
    { name: 'Medium Value', value: 40, color: '#22c55e' },
    { name: 'Low Value', value: 15, color: '#f59e0b' },
    { name: 'Churn Risk', value: 10, color: '#ef4444' },
  ],
  '90 days': [
    { name: 'High Value', value: 38, color: '#3b82f6' },
    { name: 'Medium Value', value: 38, color: '#22c55e' },
    { name: 'Low Value', value: 14, color: '#f59e0b' },
    { name: 'Churn Risk', value: 10, color: '#ef4444' },
  ],
  '1 Year': [
    { name: 'High Value', value: 40, color: '#3b82f6' },
    { name: 'Medium Value', value: 35, color: '#22c55e' },
    { name: 'Low Value', value: 15, color: '#f59e0b' },
    { name: 'Churn Risk', value: 10, color: '#ef4444' },
  ],
};

const churnRiskCustomersByRange: Record<string, Array<{ name: string; segment: string; lastOrder: string; risk: string; clv: string }>> = {
  '7 days': [
    { name: 'Carlos Mendes', segment: 'Medium Value', lastOrder: '45 days ago', risk: 'High', clv: 'R$ 850' },
    { name: 'Ana Rodrigues', segment: 'Low Value', lastOrder: '60 days ago', risk: 'High', clv: 'R$ 320' },
  ],
  '30 days': [
    { name: 'Carlos Mendes', segment: 'Medium Value', lastOrder: '45 days ago', risk: 'High', clv: 'R$ 850' },
    { name: 'Ana Rodrigues', segment: 'Low Value', lastOrder: '60 days ago', risk: 'High', clv: 'R$ 320' },
    { name: 'Paulo Santos', segment: 'High Value', lastOrder: '38 days ago', risk: 'Medium', clv: 'R$ 2,450' },
    { name: 'Maria Costa', segment: 'Medium Value', lastOrder: '52 days ago', risk: 'High', clv: 'R$ 920' },
    { name: 'João Oliveira', segment: 'Low Value', lastOrder: '70 days ago', risk: 'High', clv: 'R$ 180' },
  ],
  '90 days': [
    { name: 'Carlos Mendes', segment: 'Medium Value', lastOrder: '45 days ago', risk: 'High', clv: 'R$ 850' },
    { name: 'Ana Rodrigues', segment: 'Low Value', lastOrder: '60 days ago', risk: 'High', clv: 'R$ 320' },
    { name: 'Paulo Santos', segment: 'High Value', lastOrder: '38 days ago', risk: 'Medium', clv: 'R$ 2,450' },
    { name: 'Maria Costa', segment: 'Medium Value', lastOrder: '52 days ago', risk: 'High', clv: 'R$ 920' },
    { name: 'João Oliveira', segment: 'Low Value', lastOrder: '70 days ago', risk: 'High', clv: 'R$ 180' },
    { name: 'Fernanda Lima', segment: 'Medium Value', lastOrder: '55 days ago', risk: 'Medium', clv: 'R$ 1,120' },
    { name: 'Ricardo Pereira', segment: 'High Value', lastOrder: '42 days ago', risk: 'Low', clv: 'R$ 3,200' },
  ],
  '1 Year': [
    { name: 'Carlos Mendes', segment: 'Medium Value', lastOrder: '45 days ago', risk: 'High', clv: 'R$ 850' },
    { name: 'Ana Rodrigues', segment: 'Low Value', lastOrder: '60 days ago', risk: 'High', clv: 'R$ 320' },
    { name: 'Paulo Santos', segment: 'High Value', lastOrder: '38 days ago', risk: 'Medium', clv: 'R$ 2,450' },
    { name: 'Maria Costa', segment: 'Medium Value', lastOrder: '52 days ago', risk: 'High', clv: 'R$ 920' },
    { name: 'João Oliveira', segment: 'Low Value', lastOrder: '70 days ago', risk: 'High', clv: 'R$ 180' },
    { name: 'Fernanda Lima', segment: 'Medium Value', lastOrder: '55 days ago', risk: 'Medium', clv: 'R$ 1,120' },
    { name: 'Ricardo Pereira', segment: 'High Value', lastOrder: '42 days ago', risk: 'Low', clv: 'R$ 3,200' },
    { name: 'Juliana Alves', segment: 'Low Value', lastOrder: '65 days ago', risk: 'High', clv: 'R$ 290' },
  ],
};

const segmentBreakdownByRange: Record<string, Array<{ segment: string; customers: number; avgOrder: string; frequency: string; retention: string }>> = {
  '7 days': [
    { segment: 'High Value', customers: 435, avgOrder: 'R$ 285', frequency: '8.2/mo', retention: '92%' },
    { segment: 'Medium Value', customers: 498, avgOrder: 'R$ 145', frequency: '4.5/mo', retention: '85%' },
    { segment: 'Low Value', customers: 186, avgOrder: 'R$ 65', frequency: '2.1/mo', retention: '72%' },
    { segment: 'Churn Risk', customers: 124, avgOrder: 'R$ 95', frequency: '1.2/mo', retention: '45%' },
  ],
  '30 days': [
    { segment: 'High Value', customers: 4358, avgOrder: 'R$ 285', frequency: '8.2/mo', retention: '92%' },
    { segment: 'Medium Value', customers: 4980, avgOrder: 'R$ 145', frequency: '4.5/mo', retention: '85%' },
    { segment: 'Low Value', customers: 1868, avgOrder: 'R$ 65', frequency: '2.1/mo', retention: '72%' },
    { segment: 'Churn Risk', customers: 1244, avgOrder: 'R$ 95', frequency: '1.2/mo', retention: '45%' },
  ],
  '90 days': [
    { segment: 'High Value', customers: 13074, avgOrder: 'R$ 285', frequency: '8.2/mo', retention: '92%' },
    { segment: 'Medium Value', customers: 14940, avgOrder: 'R$ 145', frequency: '4.5/mo', retention: '85%' },
    { segment: 'Low Value', customers: 5604, avgOrder: 'R$ 65', frequency: '2.1/mo', retention: '72%' },
    { segment: 'Churn Risk', customers: 3732, avgOrder: 'R$ 95', frequency: '1.2/mo', retention: '45%' },
  ],
  '1 Year': [
    { segment: 'High Value', customers: 52296, avgOrder: 'R$ 285', frequency: '8.2/mo', retention: '92%' },
    { segment: 'Medium Value', customers: 59760, avgOrder: 'R$ 145', frequency: '4.5/mo', retention: '85%' },
    { segment: 'Low Value', customers: 22416, avgOrder: 'R$ 65', frequency: '2.1/mo', retention: '72%' },
    { segment: 'Churn Risk', customers: 14928, avgOrder: 'R$ 95', frequency: '1.2/mo', retention: '45%' },
  ],
};

const kpiDataByRange: Record<string, { customers: string; active: string; retention: string; clv: string; customersChange: number; activeChange: number; retentionChange: number; clvChange: number }> = {
  '7 days': { customers: '1,245', active: '892', retention: '85.3%', clv: '$1,250', customersChange: 5.2, activeChange: 8.5, retentionChange: 3.2, clvChange: 2.1 },
  '30 days': { customers: '12,450', active: '8,920', retention: '85.3%', clv: '$1,250', customersChange: 8.2, activeChange: 12.5, retentionChange: 3.2, clvChange: 7.8 },
  '90 days': { customers: '37,350', active: '26,760', retention: '85.3%', clv: '$1,250', customersChange: 12.4, activeChange: 18.2, retentionChange: 3.2, clvChange: 10.5 },
  '1 Year': { customers: '149,400', active: '106,920', retention: '85.3%', clv: '$1,250', customersChange: 18.7, activeChange: 25.3, retentionChange: 3.2, clvChange: 15.2 },
};

export const CustomerIntelligence: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentSegmentData = segmentDataByRange[dateRange] || segmentDataByRange['30 days'];
  const currentChurnRiskCustomers = churnRiskCustomersByRange[dateRange] || churnRiskCustomersByRange['30 days'];
  const currentSegmentBreakdown = segmentBreakdownByRange[dateRange] || segmentBreakdownByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Customer', 'Segment', 'Last Order', 'Risk Level', 'CLV'],
      ...currentChurnRiskCustomers.map(c => [c.name, c.segment, c.lastOrder, c.risk, c.clv])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `customer_intelligence_${dateRange.replace(' ', '_')}.csv`;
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
            <Skeleton className="h-80 rounded-lg" />
            <Skeleton className="h-96 rounded-lg" />
          </>
        ) : (
          <>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Customer Intelligence</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Customer segmentation and behavior analytics</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Total Customers"
            value={currentKpiData.customers}
            change={currentKpiData.customersChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Users className="h-5 w-5" />}
          />
          <KPICard
            title="Active Customers"
            value={currentKpiData.active}
            change={currentKpiData.activeChange}
            trend="up"
            description={`last ${dateRange}`}
            icon={<Target className="h-5 w-5" />}
          />
          <KPICard
            title="Retention Rate"
            value={currentKpiData.retention}
            change={currentKpiData.retentionChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<TrendingUp className="h-5 w-5" />}
          />
          <KPICard
            title="Avg Lifetime Value"
            value={currentKpiData.clv}
            change={currentKpiData.clvChange}
            trend="up"
            description="per customer"
            icon={<Clock className="h-5 w-5" />}
          />
        </div>

        {/* Segmentation Chart */}
        <SegmentationChart data={currentSegmentData} title="RFM Segment Distribution" />

        {/* Segment Breakdown Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {currentSegmentBreakdown.map((seg) => (
            <div key={seg.segment} className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700 p-4">
              <h3 className="text-sm font-medium text-gray-700 dark:text-slate-300 mb-3">{seg.segment}</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Customers</span>
                  <span className="text-white font-medium">{seg.customers.toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Avg Order</span>
                  <span className="text-white font-medium">{seg.avgOrder}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Frequency</span>
                  <span className="text-white font-medium">{seg.frequency}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Retention</span>
                  <span className={`font-medium ${parseInt(seg.retention) > 80 ? 'text-green-400' : parseInt(seg.retention) > 60 ? 'text-amber-400' : 'text-red-400'}`}>{seg.retention}</span>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Churn Risk Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Churn Risk Customers</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Customers at risk of churning</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Customer</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Segment</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Last Order</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Risk Level</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">CLV</th>
                </tr>
              </thead>
              <tbody>
                {currentChurnRiskCustomers.map((customer) => (
                  <tr key={customer.name} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{customer.name}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{customer.segment}</td>
                    <td className="p-4 text-sm text-gray-500 dark:text-slate-400">{customer.lastOrder}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        customer.risk === 'High' ? 'bg-red-600/20 text-red-600 dark:text-red-400' : 'bg-amber-600/20 text-amber-600 dark:text-amber-400'
                      }`}>
                        {customer.risk}
                      </span>
                    </td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{customer.clv}</td>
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
