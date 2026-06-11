/**
 * Supply Chain Page
 * Supply chain analytics and inventory metrics.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { KPICard } from '../../components/dashboard/kpi/KPICard';
import { RevenueChart } from '../../components/dashboard/charts/RevenueChart';
import { Progress } from '../../components/ui/progress';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useDateRange } from '../../contexts/DateRangeContext';
import { Truck, Package, Clock, AlertTriangle, Download } from 'lucide-react';

const inventoryDataByRange: Record<string, Array<{ name: string; revenue: number; target: number }>> = {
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

const stockoutAlertsByRange: Record<string, Array<{ product: string; category: string; currentStock: number; demand: number; urgency: string }>> = {
  '7 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 0, demand: 280, urgency: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 5, demand: 95, urgency: 'Critical' },
  ],
  '30 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 0, demand: 280, urgency: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 5, demand: 95, urgency: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 12, demand: 156, urgency: 'High' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 18, demand: 145, urgency: 'High' },
  ],
  '90 days': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 0, demand: 840, urgency: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 5, demand: 285, urgency: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 12, demand: 468, urgency: 'High' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 18, demand: 435, urgency: 'High' },
  ],
  '1 Year': [
    { product: 'Wireless Headphones', category: 'Electronics', currentStock: 0, demand: 3360, urgency: 'Critical' },
    { product: 'Ergonomic Office Chair', category: 'Furniture', currentStock: 5, demand: 1140, urgency: 'Critical' },
    { product: 'Smart Watch', category: 'Electronics', currentStock: 12, demand: 1872, urgency: 'High' },
    { product: 'Running Shoes', category: 'Sports', currentStock: 18, demand: 1740, urgency: 'High' },
  ],
};

const suppliersByRange: Record<string, Array<{ name: string; location: string; onTimeRate: string; avgLeadTime: string; status: string }>> = {
  '7 days': [
    { name: 'TechSupply Co', location: 'São Paulo', onTimeRate: '96%', avgLeadTime: '3 days', status: 'Active' },
    { name: 'FurnitureDirect', location: 'Rio de Janeiro', onTimeRate: '92%', avgLeadTime: '5 days', status: 'Active' },
  ],
  '30 days': [
    { name: 'TechSupply Co', location: 'São Paulo', onTimeRate: '96%', avgLeadTime: '3 days', status: 'Active' },
    { name: 'FurnitureDirect', location: 'Rio de Janeiro', onTimeRate: '92%', avgLeadTime: '5 days', status: 'Active' },
    { name: 'SportsGear Inc', location: 'Belo Horizonte', onTimeRate: '88%', avgLeadTime: '4 days', status: 'Warning' },
    { name: 'HomeEssentials', location: 'Curitiba', onTimeRate: '94%', avgLeadTime: '6 days', status: 'Active' },
  ],
  '90 days': [
    { name: 'TechSupply Co', location: 'São Paulo', onTimeRate: '96%', avgLeadTime: '3 days', status: 'Active' },
    { name: 'FurnitureDirect', location: 'Rio de Janeiro', onTimeRate: '92%', avgLeadTime: '5 days', status: 'Active' },
    { name: 'SportsGear Inc', location: 'Belo Horizonte', onTimeRate: '88%', avgLeadTime: '4 days', status: 'Warning' },
    { name: 'HomeEssentials', location: 'Curitiba', onTimeRate: '94%', avgLeadTime: '6 days', status: 'Active' },
  ],
  '1 Year': [
    { name: 'TechSupply Co', location: 'São Paulo', onTimeRate: '96%', avgLeadTime: '3 days', status: 'Active' },
    { name: 'FurnitureDirect', location: 'Rio de Janeiro', onTimeRate: '92%', avgLeadTime: '5 days', status: 'Active' },
    { name: 'SportsGear Inc', location: 'Belo Horizonte', onTimeRate: '88%', avgLeadTime: '4 days', status: 'Warning' },
    { name: 'HomeEssentials', location: 'Curitiba', onTimeRate: '94%', avgLeadTime: '6 days', status: 'Active' },
  ],
};

const kpiDataByRange: Record<string, { turnover: string; onTime: string; leadTime: string; stockouts: string; turnoverChange: number; onTimeChange: number; leadTimeChange: number; stockoutsChange: number }> = {
  '7 days': { turnover: '8.5', onTime: '94.2%', leadTime: '5.2 days', stockouts: '12', turnoverChange: 0.8, onTimeChange: 2.1, leadTimeChange: -0.5, stockoutsChange: -3 },
  '30 days': { turnover: '8.5', onTime: '94.2%', leadTime: '5.2 days', stockouts: '12', turnoverChange: 0.8, onTimeChange: 2.1, leadTimeChange: -0.5, stockoutsChange: -3 },
  '90 days': { turnover: '8.5', onTime: '94.2%', leadTime: '5.2 days', stockouts: '36', turnoverChange: 0.8, onTimeChange: 2.1, leadTimeChange: -0.5, stockoutsChange: -3 },
  '1 Year': { turnover: '8.5', onTime: '94.2%', leadTime: '5.2 days', stockouts: '144', turnoverChange: 0.8, onTimeChange: 2.1, leadTimeChange: -0.5, stockoutsChange: -3 },
};

const inventoryLevels = [
  { product: 'Wireless Headphones', stock: 45, capacity: 500, status: 'Low' },
  { product: 'Ergonomic Office Chair', stock: 89, capacity: 300, status: 'Medium' },
  { product: 'Smart Watch', stock: 156, capacity: 400, status: 'Medium' },
  { product: 'Running Shoes', stock: 312, capacity: 500, status: 'Good' },
  { product: 'Laptop Stand', stock: 178, capacity: 350, status: 'Good' },
];

export const SupplyChain: React.FC = () => {
  const [isLoading, setIsLoading] = useState(true);
  const { dateRange } = useDateRange();

  useEffect(() => {
    setIsLoading(true);
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, [dateRange]);

  const currentInventoryData = inventoryDataByRange[dateRange] || inventoryDataByRange['30 days'];
  const currentStockoutAlerts = stockoutAlertsByRange[dateRange] || stockoutAlertsByRange['30 days'];
  const currentSuppliers = suppliersByRange[dateRange] || suppliersByRange['30 days'];
  const currentKpiData = kpiDataByRange[dateRange] || kpiDataByRange['30 days'];

  const handleExportCSV = () => {
    const csvContent = [
      ['Supplier', 'Location', 'On-Time Rate', 'Avg Lead Time', 'Status'],
      ...currentSuppliers.map(s => [s.name, s.location, s.onTimeRate, s.avgLeadTime, s.status])
    ].map(row => row.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `supply_chain_${dateRange.replace(' ', '_')}.csv`;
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
            <Skeleton className="h-96 rounded-lg" />
          </>
        ) : (
          <>        
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Supply Chain</h1>
            <p className="text-gray-500 dark:text-slate-400 mt-1">Supply chain analytics and inventory metrics</p>
          </div>
          <Button onClick={handleExportCSV} className="flex items-center gap-2">
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <KPICard
            title="Inventory Turnover"
            value={currentKpiData.turnover}
            change={currentKpiData.turnoverChange}
            trend="up"
            description="times/year"
            icon={<Package className="h-5 w-5" />}
          />
          <KPICard
            title="On-Time Delivery"
            value={currentKpiData.onTime}
            change={currentKpiData.onTimeChange}
            trend="up"
            description={`vs last ${dateRange}`}
            icon={<Truck className="h-5 w-5" />}
          />
          <KPICard
            title="Lead Time"
            value={currentKpiData.leadTime}
            change={currentKpiData.leadTimeChange}
            trend={currentKpiData.leadTimeChange >= 0 ? 'up' : 'down'}
            description="avg delivery"
            icon={<Clock className="h-5 w-5" />}
          />
          <KPICard
            title="Stockouts"
            value={currentKpiData.stockouts}
            change={currentKpiData.stockoutsChange}
            trend={currentKpiData.stockoutsChange >= 0 ? 'up' : 'down'}
            description={`this ${dateRange}`}
            icon={<AlertTriangle className="h-5 w-5" />}
          />
        </div>

        {/* Inventory Chart */}
        <RevenueChart data={currentInventoryData} title={`Inventory Value Trend (${dateRange})`} />

        {/* Stockout Alerts */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Stockout Alerts</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Products requiring immediate reorder</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Product</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Category</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Current Stock</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Demand</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Urgency</th>
                </tr>
              </thead>
              <tbody>
                {currentStockoutAlerts.map((alert) => (
                  <tr key={alert.product} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{alert.product}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{alert.category}</td>
                    <td className="p-4 text-sm text-red-600 dark:text-red-400 font-medium">{alert.currentStock}</td>
                    <td className="p-4 text-sm text-gray-900 dark:text-white">{alert.demand}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        alert.urgency === 'Critical' ? 'bg-red-600/20 text-red-600 dark:text-red-400' : 'bg-amber-600/20 text-amber-600 dark:text-amber-400'
                      }`}>
                        {alert.urgency}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Inventory Levels */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Inventory Levels</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Current stock levels by product</p>
          </div>
          <div className="p-6 space-y-4">
            {inventoryLevels.map((item) => (
              <div key={item.product} className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-900 dark:text-white font-medium">{item.product}</span>
                  <span className={`text-sm font-medium ${
                    item.status === 'Low' ? 'text-red-600 dark:text-red-400' : 
                    item.status === 'Medium' ? 'text-amber-600 dark:text-amber-400' : 'text-green-600 dark:text-green-400'
                  }`}>
                    {item.stock} / {item.capacity} ({item.status})
                  </span>
                </div>
                <Progress value={(item.stock / item.capacity) * 100} />
              </div>
            ))}
          </div>
        </div>

        {/* Suppliers Table */}
        <div className="bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700">
          <div className="p-6 border-b border-gray-200 dark:border-slate-700">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Supplier Performance</h2>
            <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Supplier metrics and delivery performance</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200 dark:border-slate-700">
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Supplier</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Location</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">On-Time Rate</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Avg Lead Time</th>
                  <th className="text-left p-4 text-sm font-medium text-gray-700 dark:text-slate-300">Status</th>
                </tr>
              </thead>
              <tbody>
                {currentSuppliers.map((supplier) => (
                  <tr key={supplier.name} className="border-b border-gray-200 dark:border-slate-700 hover:bg-gray-50 dark:hover:bg-slate-700/50">
                    <td className="p-4 text-sm text-gray-900 dark:text-white font-medium">{supplier.name}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{supplier.location}</td>
                    <td className="p-4 text-sm text-green-600 dark:text-green-400 font-medium">{supplier.onTimeRate}</td>
                    <td className="p-4 text-sm text-gray-700 dark:text-slate-300">{supplier.avgLeadTime}</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        supplier.status === 'Active' ? 'bg-green-600/20 text-green-600 dark:text-green-400' : 'bg-amber-600/20 text-amber-600 dark:text-amber-400'
                      }`}>
                        {supplier.status}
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
