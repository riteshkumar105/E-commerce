/**
 * Marketing ROI Page
 * Marketing campaign performance and ROI analytics.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { SentimentChart } from '../../components/dashboard/charts/SentimentChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { Target, DollarSign, TrendingUp, Users, Download } from 'lucide-react';

const sentimentDataByRange: Record<string, Array<{ name: string; positive: number; neutral: number; negative: number }>> = {
  '7 days': [
    { name: 'Email Campaign', positive: 65, neutral: 25, negative: 10 },
    { name: 'Social Media', positive: 72, neutral: 20, negative: 8 },
  ],
  '30 days': [
    { name: 'Email Campaign', positive: 65, neutral: 25, negative: 10 },
    { name: 'Social Media', positive: 72, neutral: 20, negative: 8 },
    { name: 'PPC Ads', positive: 58, neutral: 30, negative: 12 },
    { name: 'Content Marketing', positive: 80, neutral: 15, negative: 5 },
  ],
  '90 days': [
    { name: 'Email Campaign', positive: 65, neutral: 25, negative: 10 },
    { name: 'Social Media', positive: 72, neutral: 20, negative: 8 },
    { name: 'PPC Ads', positive: 58, neutral: 30, negative: 12 },
    { name: 'Content Marketing', positive: 80, neutral: 15, negative: 5 },
  ],
  '1 Year': [
    { name: 'Email Campaign', positive: 65, neutral: 25, negative: 10 },
    { name: 'Social Media', positive: 72, neutral: 20, negative: 8 },
    { name: 'PPC Ads', positive: 58, neutral: 30, negative: 12 },
    { name: 'Content Marketing', positive: 80, neutral: 15, negative: 5 },
  ],
};

const campaignPerformanceByRange: Record<string, Array<{ name: string; type: string; spend: string; revenue: string; roas: string; ctr: string; cpa: string; conversions: number }>> = {
  '7 days': [
    { name: 'Summer Sale', type: 'Email', spend: 'R$ 5,000', revenue: 'R$ 22,500', roas: '4.5', ctr: '3.2%', cpa: 'R$ 8.50', conversions: 588 },
    { name: 'Social Boost', type: 'Social Media', spend: 'R$ 8,333', revenue: 'R$ 31,667', roas: '3.8', ctr: '2.8%', cpa: 'R$ 12.50', conversions: 667 },
  ],
  '30 days': [
    { name: 'Summer Sale', type: 'Email', spend: 'R$ 15,000', revenue: 'R$ 67,500', roas: '4.5', ctr: '3.2%', cpa: 'R$ 8.50', conversions: 1765 },
    { name: 'Social Boost', type: 'Social Media', spend: 'R$ 25,000', revenue: 'R$ 95,000', roas: '3.8', ctr: '2.8%', cpa: 'R$ 12.50', conversions: 2000 },
    { name: 'Google Ads', type: 'PPC', spend: 'R$ 45,000', revenue: 'R$ 162,000', roas: '3.6', ctr: '4.1%', cpa: 'R$ 15.00', conversions: 3000 },
    { name: 'Content Series', type: 'Content', spend: 'R$ 12,000', revenue: 'R$ 48,000', roas: '4.0', ctr: '1.9%', cpa: 'R$ 10.00', conversions: 1200 },
    { name: 'Retargeting', type: 'PPC', spend: 'R$ 28,000', revenue: 'R$ 112,000', roas: '4.0', ctr: '5.2%', cpa: 'R$ 14.00', conversions: 2000 },
  ],
  '90 days': [
    { name: 'Summer Sale', type: 'Email', spend: 'R$ 45,000', revenue: 'R$ 202,500', roas: '4.5', ctr: '3.2%', cpa: 'R$ 8.50', conversions: 5295 },
    { name: 'Social Boost', type: 'Social Media', spend: 'R$ 75,000', revenue: 'R$ 285,000', roas: '3.8', ctr: '2.8%', cpa: 'R$ 12.50', conversions: 6000 },
    { name: 'Google Ads', type: 'PPC', spend: 'R$ 135,000', revenue: 'R$ 486,000', roas: '3.6', ctr: '4.1%', cpa: 'R$ 15.00', conversions: 9000 },
    { name: 'Content Series', type: 'Content', spend: 'R$ 36,000', revenue: 'R$ 144,000', roas: '4.0', ctr: '1.9%', cpa: 'R$ 10.00', conversions: 3600 },
    { name: 'Retargeting', type: 'PPC', spend: 'R$ 84,000', revenue: 'R$ 336,000', roas: '4.0', ctr: '5.2%', cpa: 'R$ 14.00', conversions: 6000 },
  ],
  '1 Year': [
    { name: 'Summer Sale', type: 'Email', spend: 'R$ 180,000', revenue: 'R$ 810,000', roas: '4.5', ctr: '3.2%', cpa: 'R$ 8.50', conversions: 21180 },
    { name: 'Social Boost', type: 'Social Media', spend: 'R$ 300,000', revenue: 'R$ 1,140,000', roas: '3.8', ctr: '2.8%', cpa: 'R$ 12.50', conversions: 24000 },
    { name: 'Google Ads', type: 'PPC', spend: 'R$ 540,000', revenue: 'R$ 1,944,000', roas: '3.6', ctr: '4.1%', cpa: 'R$ 15.00', conversions: 36000 },
    { name: 'Content Series', type: 'Content', spend: 'R$ 144,000', revenue: 'R$ 576,000', roas: '4.0', ctr: '1.9%', cpa: 'R$ 10.00', conversions: 14400 },
    { name: 'Retargeting', type: 'PPC', spend: 'R$ 336,000', revenue: 'R$ 1,344,000', roas: '4.0', ctr: '5.2%', cpa: 'R$ 14.00', conversions: 24000 },
  ],
};

const kpiDataByRange: Record<string, { roi: string; spend: string; conversion: string; reach: string; roiChange: number; spendChange: number; conversionChange: number; reachChange: number }> = {
  '7 days': { roi: '325%', spend: 'R$ 13,333', conversion: '4.8%', reach: '625K', roiChange: 15.2, spendChange: 8.5, conversionChange: 1.2, reachChange: 22.3 },
  '30 days': { roi: '325%', spend: 'R$ 125,000', conversion: '4.8%', reach: '2.5M', roiChange: 15.2, spendChange: 8.5, conversionChange: 1.2, reachChange: 22.3 },
  '90 days': { roi: '325%', spend: 'R$ 375,000', conversion: '4.8%', reach: '7.5M', roiChange: 15.2, spendChange: 8.5, conversionChange: 1.2, reachChange: 22.3 },
  '1 Year': { roi: '325%', spend: 'R$ 1,500,000', conversion: '4.8%', reach: '30M', roiChange: 15.2, spendChange: 8.5, conversionChange: 1.2, reachChange: 22.3 },
};

export const MarketingROI: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentSentimentData = sentimentDataByRange[dateRange] || sentimentDataByRange['30 days'];
  const currentCampaignPerformance = campaignPerformanceByRange[dateRange] || campaignPerformanceByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Campaign', 'Type', 'Spend', 'Revenue', 'ROAS', 'CTR', 'CPA', 'Conversions'],
      ...currentCampaignPerformance.map(c => [c.name, c.type, c.spend, c.revenue, c.roas, c.ctr, c.cpa, c.conversions])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `marketing_roi_${dateRange.replace(' ', '_')}.csv`;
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
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Marketing ROI</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Campaign performance and ROI analytics</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Total ROI"
            value={currentKpiData.roi}
            change={currentKpiData.roiChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Target className="h-5 w-5" />}
          />
          <KPICard
            title="Marketing Spend"
            value={currentKpiData.spend}
            change={currentKpiData.spendChange}
            trend="up"
            description={`this ${dateRange}`}
            icon={<DollarSign className="h-5 w-5" />}
          />
          <KPICard
            title="Conversion Rate"
            value={currentKpiData.conversion}
            change={currentKpiData.conversionChange}
            trend="up"
            description="campaign avg"
            icon={<TrendingUp className="h-5 w-5" />}
          />
          <KPICard
            title="Campaign Reach"
            value={currentKpiData.reach}
            change={currentKpiData.reachChange}
            trend="up"
            description="impressions"
            icon={<Users className="h-5 w-5" />}
          />
        </div>

        {/* Sentiment Chart */}
        <SentimentChart data={currentSentimentData} title="Campaign Sentiment Analysis" />

        {/* Campaign Performance Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Campaign Performance</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Detailed campaign metrics and ROI</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Campaign</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Type</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Spend</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Revenue</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">ROAS</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">CTR</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">CPA</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Conversions</th>
                </tr>
              </thead>
              <tbody>
                {currentCampaignPerformance.map((campaign) => (
                  <tr key={campaign.name} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{campaign.name}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{campaign.type}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white">{campaign.spend}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{campaign.revenue}</td>
                    <td className="p-4 text-sm text-green-600 dark:text-green-400 font-medium">{campaign.roas}x</td>
                    <td className="p-4 text-sm text-blue-600 dark:text-blue-400 font-medium">{campaign.ctr}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{campaign.cpa}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{campaign.conversions.toLocaleString()}</td>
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
