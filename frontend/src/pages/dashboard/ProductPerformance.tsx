/**
 * Product Performance Page
 * Product analytics and performance metrics.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { RevenueChart } from '../../components/dashboard/charts/RevenueChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { Package, TrendingUp, Star, AlertCircle, Download } from 'lucide-react';

const productDataByRange: Record<string, Array<{ name: string; revenue: number; target: number }>> = {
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
    { name: 'Q1', revenue: 328000, target: 300000 },
    { name: 'Q2', revenue: 375000, target: 350000 },
    { name: 'Q3', revenue: 412000, target: 390000 },
    { name: 'Q4', revenue: 458000, target: 430000 },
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

const categoryBreakdownByRange: Record<string, Array<{ category: string; products: number; revenue: string; avgRating: number }>> = {
  '7 days': [
    { category: 'Electronics', products: 48, revenue: 'R$ 28,500', avgRating: 4.6 },
    { category: 'Furniture', products: 32, revenue: 'R$ 19,500', avgRating: 4.4 },
    { category: 'Clothing', products: 24, revenue: 'R$ 14,800', avgRating: 4.3 },
    { category: 'Home & Garden', products: 18, revenue: 'R$ 12,000', avgRating: 4.5 },
    { category: 'Sports', products: 2, revenue: 'R$ 6,000', avgRating: 4.7 },
  ],
  '30 days': [
    { category: 'Electronics', products: 485, revenue: 'R$ 285,000', avgRating: 4.6 },
    { category: 'Furniture', products: 320, revenue: 'R$ 195,000', avgRating: 4.4 },
    { category: 'Clothing', products: 245, revenue: 'R$ 148,000', avgRating: 4.3 },
    { category: 'Home & Garden', products: 180, revenue: 'R$ 120,000', avgRating: 4.5 },
    { category: 'Sports', products: 20, revenue: 'R$ 60,000', avgRating: 4.7 },
  ],
  '90 days': [
    { category: 'Electronics', products: 1455, revenue: 'R$ 855,000', avgRating: 4.6 },
    { category: 'Furniture', products: 960, revenue: 'R$ 585,000', avgRating: 4.4 },
    { category: 'Clothing', products: 735, revenue: 'R$ 444,000', avgRating: 4.3 },
    { category: 'Home & Garden', products: 540, revenue: 'R$ 360,000', avgRating: 4.5 },
    { category: 'Sports', products: 60, revenue: 'R$ 180,000', avgRating: 4.7 },
  ],
  '1 Year': [
    { category: 'Electronics', products: 5820, revenue: 'R$ 3,420,000', avgRating: 4.6 },
    { category: 'Furniture', products: 3840, revenue: 'R$ 2,340,000', avgRating: 4.4 },
    { category: 'Clothing', products: 2940, revenue: 'R$ 1,776,000', avgRating: 4.3 },
    { category: 'Home & Garden', products: 2160, revenue: 'R$ 1,440,000', avgRating: 4.5 },
    { category: 'Sports', products: 240, revenue: 'R$ 720,000', avgRating: 4.7 },
  ],
};

const kpiDataByRange: Record<string, { products: string; performers: string; rating: string; lowStock: string; productsChange: number; performersChange: number; ratingChange: number; lowStockChange: number }> = {
  '7 days': { products: '125', performers: '12', rating: '4.5', lowStock: '45', productsChange: 5.2, performersChange: 8.5, ratingChange: 0.2, lowStockChange: -12 },
  '30 days': { products: '1,250', performers: '125', rating: '4.5', lowStock: '45', productsChange: 5.2, performersChange: 8.5, ratingChange: 0.2, lowStockChange: -12 },
  '90 days': { products: '3,750', performers: '375', rating: '4.5', lowStock: '45', productsChange: 5.2, performersChange: 8.5, ratingChange: 0.2, lowStockChange: -12 },
  '1 Year': { products: '15,000', performers: '1,500', rating: '4.5', lowStock: '45', productsChange: 5.2, performersChange: 8.5, ratingChange: 0.2, lowStockChange: -12 },
};

export const ProductPerformance: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentProductData = productDataByRange[dateRange] || productDataByRange['30 days'];
  const currentTopProducts = topProductsByRange[dateRange] || topProductsByRange['30 days'];
  const currentCategoryBreakdown = categoryBreakdownByRange[dateRange] || categoryBreakdownByRange['30 days'];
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
    a.download = `product_performance_${dateRange.replace(' ', '_')}.csv`;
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
            <Skeleton className="h-80 rounded-lg" />
          </>
        ) : (
          <>        
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Product Performance</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Product analytics and performance metrics</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Total Products"
            value={currentKpiData.products}
            change={currentKpiData.productsChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Package className="h-5 w-5" />}
          />
          <KPICard
            title="Top Performers"
            value={currentKpiData.performers}
            change={currentKpiData.performersChange}
            trend="up"
            description="products"
            icon={<Star className="h-5 w-5" />}
          />
          <KPICard
            title="Avg Rating"
            value={currentKpiData.rating}
            change={currentKpiData.ratingChange}
            trend="up"
            description="out of 5"
            icon={<TrendingUp className="h-5 w-5" />}
          />
          <KPICard
            title="Low Stock Items"
            value={currentKpiData.lowStock}
            change={currentKpiData.lowStockChange}
            trend={currentKpiData.lowStockChange >= 0 ? 'up' : 'down'}
            description="items"
            icon={<AlertCircle className="h-5 w-5" />}
          />
        </div>

        {/* Revenue Chart */}
        <RevenueChart data={currentProductData} title={`Product Revenue Trend (${dateRange})`} />

        {/* Top Products Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Top Products</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Best-performing products by revenue</p>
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

        {/* Category Breakdown */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Category Breakdown</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Performance by product category</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Category</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Products</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Revenue</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Avg Rating</th>
                </tr>
              </thead>
              <tbody>
                {currentCategoryBreakdown.map((cat) => (
                  <tr key={cat.category} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{cat.category}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{cat.products}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{cat.revenue}</td>
                    <td className="p-4 text-sm text-amber-600 dark:text-amber-400 font-medium">★ {cat.avgRating}</td>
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
