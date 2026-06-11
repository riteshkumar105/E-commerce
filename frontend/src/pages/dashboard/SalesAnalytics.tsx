/**
 * Sales Analytics Page
 * Detailed sales analytics with revenue charts and metrics.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { RevenueChart } from '../../components/dashboard/charts/RevenueChart';
import { SegmentationChart } from '../../components/dashboard/charts/SegmentationChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { DollarSign, TrendingUp, ShoppingCart, Target, Download } from 'lucide-react';

const salesDataByRange: Record<string, Array<{ name: string; revenue: number; target: number }>> = {
  '7 days': [
    { name: 'Day 1', revenue: 4500, target: 4200 },
    { name: 'Day 2', revenue: 5200, target: 4800 },
    { name: 'Day 3', revenue: 4800, target: 5000 },
    { name: 'Day 4', revenue: 6100, target: 5500 },
    { name: 'Day 5', revenue: 5500, target: 5800 },
    { name: 'Day 6', revenue: 6700, target: 6200 },
    { name: 'Day 7', revenue: 7200, target: 6800 },
  ],
  '30 days': [
    { name: 'Jan', revenue: 45000, target: 40000 },
    { name: 'Feb', revenue: 52000, target: 45000 },
    { name: 'Mar', revenue: 48000, target: 50000 },
    { name: 'Apr', revenue: 61000, target: 55000 },
    { name: 'May', revenue: 55000, target: 60000 },
    { name: 'Jun', revenue: 67000, target: 65000 },
  ],
  '90 days': [
    { name: 'Month 1', revenue: 145000, target: 135000 },
    { name: 'Month 2', revenue: 168000, target: 155000 },
    { name: 'Month 3', revenue: 183000, target: 175000 },
  ],
  '1 Year': [
    { name: 'Jan', revenue: 45000, target: 40000 },
    { name: 'Feb', revenue: 52000, target: 45000 },
    { name: 'Mar', revenue: 48000, target: 50000 },
    { name: 'Apr', revenue: 61000, target: 55000 },
    { name: 'May', revenue: 55000, target: 60000 },
    { name: 'Jun', revenue: 67000, target: 65000 },
    { name: 'Jul', revenue: 72000, target: 70000 },
    { name: 'Aug', revenue: 68000, target: 75000 },
    { name: 'Sep', revenue: 75000, target: 80000 },
    { name: 'Oct', revenue: 82000, target: 85000 },
    { name: 'Nov', revenue: 89000, target: 90000 },
    { name: 'Dec', revenue: 95000, target: 95000 },
  ],
};

const categoryDataByRange: Record<string, Array<{ name: string; value: number; color: string }>> = {
  '7 days': [
    { name: 'Electronics', value: 28500, color: '#3b82f6' },
    { name: 'Furniture', value: 19500, color: '#22c55e' },
    { name: 'Clothing', value: 14800, color: '#f59e0b' },
    { name: 'Home & Garden', value: 12000, color: '#ef4444' },
    { name: 'Sports', value: 6000, color: '#8b5cf6' },
  ],
  '30 days': [
    { name: 'Electronics', value: 285000, color: '#3b82f6' },
    { name: 'Furniture', value: 195000, color: '#22c55e' },
    { name: 'Clothing', value: 148000, color: '#f59e0b' },
    { name: 'Home & Garden', value: 120000, color: '#ef4444' },
    { name: 'Sports', value: 60000, color: '#8b5cf6' },
  ],
  '90 days': [
    { name: 'Electronics', value: 855000, color: '#3b82f6' },
    { name: 'Furniture', value: 585000, color: '#22c55e' },
    { name: 'Clothing', value: 444000, color: '#f59e0b' },
    { name: 'Home & Garden', value: 360000, color: '#ef4444' },
    { name: 'Sports', value: 180000, color: '#8b5cf6' },
  ],
  '1 Year': [
    { name: 'Electronics', value: 3420000, color: '#3b82f6' },
    { name: 'Furniture', value: 2340000, color: '#22c55e' },
    { name: 'Clothing', value: 1776000, color: '#f59e0b' },
    { name: 'Home & Garden', value: 1440000, color: '#ef4444' },
    { name: 'Sports', value: 720000, color: '#8b5cf6' },
  ],
};

const topProductsByRange: Record<string, Array<{ name: string; category: string; revenue: string; margin: string; stock: number; rating: number }>> = {
  '7 days': [
    { name: 'Wireless Headphones', category: 'Electronics', revenue: 'R$ 8,950', margin: '35%', stock: 245, rating: 4.8 },
    { name: 'Ergonomic Office Chair', category: 'Furniture', revenue: 'R$ 6,720', margin: '42%', stock: 89, rating: 4.6 },
    { name: 'Smart Watch', category: 'Electronics', revenue: 'R$ 5,480', margin: '38%', stock: 156, rating: 4.7 },
  ],
  '30 days': [
    { name: 'Wireless Headphones', category: 'Electronics', revenue: 'R$ 89,500', margin: '35%', stock: 245, rating: 4.8 },
    { name: 'Ergonomic Office Chair', category: 'Furniture', revenue: 'R$ 67,200', margin: '42%', stock: 89, rating: 4.6 },
    { name: 'Smart Watch', category: 'Electronics', revenue: 'R$ 54,800', margin: '38%', stock: 156, rating: 4.7 },
    { name: 'Running Shoes', category: 'Sports', revenue: 'R$ 42,300', margin: '45%', stock: 312, rating: 4.5 },
    { name: 'Laptop Stand', category: 'Electronics', revenue: 'R$ 38,900', margin: '40%', stock: 178, rating: 4.4 },
  ],
  '90 days': [
    { name: 'Wireless Headphones', category: 'Electronics', revenue: 'R$ 268,500', margin: '35%', stock: 245, rating: 4.8 },
    { name: 'Ergonomic Office Chair', category: 'Furniture', revenue: 'R$ 201,600', margin: '42%', stock: 89, rating: 4.6 },
    { name: 'Smart Watch', category: 'Electronics', revenue: 'R$ 164,400', margin: '38%', stock: 156, rating: 4.7 },
    { name: 'Running Shoes', category: 'Sports', revenue: 'R$ 126,900', margin: '45%', stock: 312, rating: 4.5 },
    { name: 'Laptop Stand', category: 'Electronics', revenue: 'R$ 116,700', margin: '40%', stock: 178, rating: 4.4 },
  ],
  '1 Year': [
    { name: 'Wireless Headphones', category: 'Electronics', revenue: 'R$ 1,074,000', margin: '35%', stock: 245, rating: 4.8 },
    { name: 'Ergonomic Office Chair', category: 'Furniture', revenue: 'R$ 806,400', margin: '42%', stock: 89, rating: 4.6 },
    { name: 'Smart Watch', category: 'Electronics', revenue: 'R$ 657,600', margin: '38%', stock: 156, rating: 4.7 },
    { name: 'Running Shoes', category: 'Sports', revenue: 'R$ 507,600', margin: '45%', stock: 312, rating: 4.5 },
    { name: 'Laptop Stand', category: 'Electronics', revenue: 'R$ 466,800', margin: '40%', stock: 178, rating: 4.4 },
  ],
};

const kpiDataByRange: Record<string, { revenue: string; aov: string; growth: string; target: string; revenueChange: number; aovChange: number; growthChange: number; targetChange: number }> = {
  '7 days': { revenue: '$41,000', aov: '$92.50', growth: '8.3%', target: '95%', revenueChange: 8.5, aovChange: 2.1, growthChange: 8.3, targetChange: 3 },
  '30 days': { revenue: '$328,000', aov: '$95.20', growth: '12.5%', target: '98%', revenueChange: 12.5, aovChange: 5.2, growthChange: 12.5, targetChange: 5 },
  '90 days': { revenue: '$496,000', aov: '$94.80', growth: '15.8%', target: '97%', revenueChange: 15.8, aovChange: 4.8, growthChange: 15.8, targetChange: 4 },
  '1 Year': { revenue: '$1,573,000', aov: '$93.50', growth: '24.3%', target: '95%', revenueChange: 18.5, aovChange: 5.2, growthChange: 24.3, targetChange: 5 },
};

export const SalesAnalytics: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentSalesData = salesDataByRange[dateRange] || salesDataByRange['30 days'];
  const currentCategoryData = categoryDataByRange[dateRange] || categoryDataByRange['30 days'];
  const currentTopProducts = topProductsByRange[dateRange] || topProductsByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Product', 'Category', 'Revenue', 'Margin', 'Stock', 'Rating'],
      ...currentTopProducts.map(p => [p.name, p.category, p.revenue, p.margin, p.stock, p.rating])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sales_analytics_${dateRange.replace(' ', '_')}.csv`;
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
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Sales Analytics</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Detailed sales performance metrics</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Total Revenue"
            value={currentKpiData.revenue}
            change={currentKpiData.revenueChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<DollarSign className="h-5 w-5" />}
          />
          <KPICard
            title="Average Order Value"
            value={currentKpiData.aov}
            change={currentKpiData.aovChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<ShoppingCart className="h-5 w-5" />}
          />
          <KPICard
            title="Sales Growth"
            value={currentKpiData.growth}
            change={currentKpiData.growthChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<TrendingUp className="h-5 w-5" />}
          />
          <KPICard
            title="Target Achievement"
            value={currentKpiData.target}
            change={currentKpiData.targetChange}
            trend="up"
            description={`of ${dateRange} target`}
            icon={<Target className="h-5 w-5" />}
          />
        </div>

        {/* Revenue Chart */}
        <RevenueChart data={currentSalesData} title={`Revenue Trend (${dateRange})`} />

        {/* Sales by Category */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <SegmentationChart data={currentCategoryData} title="Sales by Category" />
          <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700 p-6">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">Category Performance</h2>
            <div className="space-y-4">
              {currentCategoryData.map((cat) => (
                <div key={cat.name} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: cat.color }}></div>
                    <span className="text-sm text-gray-700 dark:text-slate-300">{cat.name}</span>
                  </div>
                  <span className="text-sm font-medium text-gray-900 dark:text-white">R$ {cat.value.toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Top Performing Products */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Top Performing Products</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Best-selling products by revenue</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Product</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Category</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Revenue</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Margin</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Stock</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Rating</th>
                </tr>
              </thead>
              <tbody>
                {currentTopProducts.map((product) => (
                  <tr key={product.name} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{product.name}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{product.category}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{product.revenue}</td>
                    <td className="p-4 text-sm text-green-600 dark:text-green-400 font-medium">{product.margin}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{product.stock}</td>
                    <td className="p-4 text-sm text-amber-600 dark:text-amber-400 font-medium">★ {product.rating}</td>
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
