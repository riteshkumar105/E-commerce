/**
 * Overview Page
 * Main dashboard overview with key metrics and charts.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { RevenueChart } from '../../components/dashboard/charts/RevenueChart';
import { SegmentationChart } from '../../components/dashboard/charts/SegmentationChart';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { DollarSign, Users, ShoppingCart, TrendingUp, Download } from 'lucide-react';

const revenueDataByRange: Record<string, Array<{ name: string; revenue: number; target: number }>> = {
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

const recentOrdersByRange: Record<string, Array<{ id: string; customer: string; product: string; amount: string; status: string; date: string }>> = {
  '7 days': [
    { id: 'ORD-001', customer: 'Maria Silva', product: 'Smartphone Case', amount: 'R$ 89.90', status: 'Delivered', date: '2024-05-15' },
    { id: 'ORD-002', customer: 'João Santos', product: 'Wireless Headphones', amount: 'R$ 299.00', status: 'Shipped', date: '2024-05-15' },
    { id: 'ORD-003', customer: 'Ana Costa', product: 'Laptop Stand', amount: 'R$ 149.90', status: 'Processing', date: '2024-05-14' },
  ],
  '30 days': [
    { id: 'ORD-001', customer: 'Maria Silva', product: 'Smartphone Case', amount: 'R$ 89.90', status: 'Delivered', date: '2024-05-15' },
    { id: 'ORD-002', customer: 'João Santos', product: 'Wireless Headphones', amount: 'R$ 299.00', status: 'Shipped', date: '2024-05-15' },
    { id: 'ORD-003', customer: 'Ana Costa', product: 'Laptop Stand', amount: 'R$ 149.90', status: 'Processing', date: '2024-05-14' },
    { id: 'ORD-004', customer: 'Carlos Oliveira', product: 'USB-C Hub', amount: 'R$ 79.90', status: 'Delivered', date: '2024-05-14' },
    { id: 'ORD-005', customer: 'Fernanda Lima', product: 'Mechanical Keyboard', amount: 'R$ 449.00', status: 'Shipped', date: '2024-05-13' },
  ],
  '90 days': [
    { id: 'ORD-001', customer: 'Maria Silva', product: 'Smartphone Case', amount: 'R$ 89.90', status: 'Delivered', date: '2024-05-15' },
    { id: 'ORD-002', customer: 'João Santos', product: 'Wireless Headphones', amount: 'R$ 299.00', status: 'Shipped', date: '2024-05-15' },
    { id: 'ORD-003', customer: 'Ana Costa', product: 'Laptop Stand', amount: 'R$ 149.90', status: 'Processing', date: '2024-05-14' },
    { id: 'ORD-004', customer: 'Carlos Oliveira', product: 'USB-C Hub', amount: 'R$ 79.90', status: 'Delivered', date: '2024-05-14' },
    { id: 'ORD-005', customer: 'Fernanda Lima', product: 'Mechanical Keyboard', amount: 'R$ 449.00', status: 'Shipped', date: '2024-05-13' },
    { id: 'ORD-006', customer: 'Ricardo Pereira', product: 'Gaming Mouse', amount: 'R$ 189.90', status: 'Delivered', date: '2024-05-12' },
    { id: 'ORD-007', customer: 'Juliana Alves', product: 'Monitor Stand', amount: 'R$ 129.00', status: 'Shipped', date: '2024-05-11' },
  ],
  '1 Year': [
    { id: 'ORD-001', customer: 'Maria Silva', product: 'Smartphone Case', amount: 'R$ 89.90', status: 'Delivered', date: '2024-05-15' },
    { id: 'ORD-002', customer: 'João Santos', product: 'Wireless Headphones', amount: 'R$ 299.00', status: 'Shipped', date: '2024-05-15' },
    { id: 'ORD-003', customer: 'Ana Costa', product: 'Laptop Stand', amount: 'R$ 149.90', status: 'Processing', date: '2024-05-14' },
    { id: 'ORD-004', customer: 'Carlos Oliveira', product: 'USB-C Hub', amount: 'R$ 79.90', status: 'Delivered', date: '2024-05-14' },
    { id: 'ORD-005', customer: 'Fernanda Lima', product: 'Mechanical Keyboard', amount: 'R$ 449.00', status: 'Shipped', date: '2024-05-13' },
    { id: 'ORD-006', customer: 'Ricardo Pereira', product: 'Gaming Mouse', amount: 'R$ 189.90', status: 'Delivered', date: '2024-05-12' },
    { id: 'ORD-007', customer: 'Juliana Alves', product: 'Monitor Stand', amount: 'R$ 129.00', status: 'Shipped', date: '2024-05-11' },
    { id: 'ORD-008', customer: 'Marcos Costa', product: 'Webcam HD', amount: 'R$ 249.00', status: 'Delivered', date: '2024-05-10' },
    { id: 'ORD-009', customer: 'Patricia Souza', product: 'Desk Lamp', amount: 'R$ 89.00', status: 'Processing', date: '2024-05-09' },
    { id: 'ORD-010', customer: 'André Lima', product: 'Ergonomic Chair', amount: 'R$ 899.00', status: 'Shipped', date: '2024-05-08' },
  ],
};

const kpiDataByRange: Record<string, { revenue: string; customers: string; orders: string; conversion: string; revenueChange: number; customersChange: number; ordersChange: number; conversionChange: number }> = {
  '7 days': { revenue: '$41,000', customers: '2,450', orders: '1,890', conversion: '3.8%', revenueChange: 8.5, customersChange: 5.2, ordersChange: 7.8, conversionChange: 1.2 },
  '30 days': { revenue: '$328,000', customers: '12,450', orders: '8,920', conversion: '3.2%', revenueChange: 12.5, customersChange: 8.2, ordersChange: 15.3, conversionChange: -2.1 },
  '90 days': { revenue: '$496,000', customers: '28,500', orders: '21,340', conversion: '3.5%', revenueChange: 15.8, customersChange: 12.4, ordersChange: 18.2, conversionChange: 0.8 },
  '1 Year': { revenue: '$1,573,000', customers: '98,500', orders: '72,450', conversion: '3.4%', revenueChange: 22.5, customersChange: 18.7, ordersChange: 25.3, conversionChange: 1.5 },
};

export const Overview: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentRevenueData = revenueDataByRange[dateRange] || revenueDataByRange['30 days'];
  const currentSegmentData = segmentDataByRange[dateRange] || segmentDataByRange['30 days'];
  const currentRecentOrders = recentOrdersByRange[dateRange] || recentOrdersByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Order ID', 'Customer', 'Product', 'Amount', 'Status', 'Date'],
      ...currentRecentOrders.map(order => [
        order.id,
        order.customer,
        order.product,
        order.amount,
        order.status,
        order.date
      ])
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `overview_orders_${dateRange.replace(' ', '_')}.csv`;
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
                <div key={i} className="bg-slate-800 rounded-lg border border-slate-700 p-6 space-y-4">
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
            <Skeleton className="h-96 rounded-lg" />
          </>
        ) : (
          <>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white">Overview</h1>
            <p className="text-slate-400 mt-1">Welcome to your analytics dashboard</p>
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
            title="Total Customers"
            value={currentKpiData.customers}
            change={currentKpiData.customersChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Users className="h-5 w-5" />}
          />
          <KPICard
            title="Total Orders"
            value={currentKpiData.orders}
            change={currentKpiData.ordersChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<ShoppingCart className="h-5 w-5" />}
          />
          <KPICard
            title="Conversion Rate"
            value={currentKpiData.conversion}
            change={currentKpiData.conversionChange}
            trend={currentKpiData.conversionChange >= 0 ? 'up' : 'down'}
            description={`vs last ${dateRange}`}
            icon={<TrendingUp className="h-5 w-5" />}
          />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <RevenueChart data={currentRevenueData} title={`Revenue Trend (${dateRange})`} />
          <SegmentationChart data={currentSegmentData} title="Customer Segments" />
        </div>

        {/* Recent Orders Table */}
        <div className="bg-slate-800 rounded-lg border border-slate-700">
          <div className="p-6 border-b border-slate-700">
            <h2 className="text-xl font-semibold text-white">Recent Orders</h2>
            <p className="text-sm text-slate-400 mt-1">Latest customer orders</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Order ID</th>
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Customer</th>
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Product</th>
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Amount</th>
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Status</th>
                  <th className="text-left p-4 text-sm font-medium text-slate-300">Date</th>
                </tr>
              </thead>
              <tbody>
                {currentRecentOrders.map((order) => (
                  <tr key={order.id} className="border-b border-slate-700 hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-white">{order.id}</td>
                    <td className="p-4 text-sm text-slate-300">{order.customer}</td>
                    <td className="p-4 text-sm text-slate-300">{order.product}</td>
                    <td className="p-4 text-sm text-white font-medium">{order.amount}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        order.status === 'Delivered' ? 'bg-green-600/20 text-green-400' :
                        order.status === 'Shipped' ? 'bg-blue-600/20 text-blue-400' :
                        'bg-amber-600/20 text-amber-400'
                      }`}>
                        {order.status}
                      </span>
                    </td>
                    <td className="p-4 text-sm text-slate-400">{order.date}</td>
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
