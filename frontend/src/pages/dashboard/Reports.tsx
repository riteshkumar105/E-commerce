/**
 * Reports Page
 * List of downloadable reports with filtering.
 */

import React, { useState, useEffect } from 'react';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Download, FileText, Calendar, HardDrive } from 'lucide-react';

const reports = [
  { id: 1, title: 'Monthly Sales Report', description: 'Comprehensive sales analysis for the month', date: '2024-05-01', size: '2.4 MB', type: 'Sales' },
  { id: 2, title: 'Customer Segmentation Analysis', description: 'RFM analysis and customer segments', date: '2024-05-01', size: '1.8 MB', type: 'Customer' },
  { id: 3, title: 'Demand Forecast Summary', description: 'AI-powered demand predictions', date: '2024-04-28', size: '3.1 MB', type: 'Forecast' },
  { id: 4, title: 'Marketing Campaign ROI', description: 'Campaign performance metrics', date: '2024-04-25', size: '1.5 MB', type: 'Marketing' },
  { id: 5, title: 'Quarterly Sales Report', description: 'Q1 2024 sales performance', date: '2024-04-01', size: '4.2 MB', type: 'Sales' },
  { id: 6, title: 'Churn Risk Analysis', description: 'Customer churn predictions', date: '2024-03-28', size: '2.0 MB', type: 'Customer' },
  { id: 7, title: 'Inventory Optimization', description: 'Stock level recommendations', date: '2024-03-25', size: '1.2 MB', type: 'Forecast' },
  { id: 8, title: 'Marketing Spend Analysis', description: 'Budget allocation and ROI', date: '2024-03-20', size: '1.9 MB', type: 'Marketing' },
];

export const Reports: React.FC = () => {
  const [filter, setFilter] = useState('All');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setIsLoading(false), 500);
    return () => clearTimeout(timer);
  }, []);

  const filteredReports = filter === 'All' 
    ? reports 
    : reports.filter(r => r.type === filter);

  const handleDownload = (report: typeof reports[0]) => {
    const csvContent = `Report: ${report.title}\nDate: ${report.date}\nType: ${report.type}\nDescription: ${report.description}`;
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${report.title.replace(/\s+/g, '_')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {isLoading ? (
          <>
            <div className="space-y-2">
              <Skeleton className="h-8 w-32" />
              <Skeleton className="h-4 w-64" />
            </div>
            <div className="flex gap-2 flex-wrap">
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} className="h-10 w-20 rounded-lg" />
              ))}
            </div>
            <div className="space-y-4">
              {[1, 2, 3, 4].map((i) => (
                <Card key={i} className="bg-white dark:bg-slate-800 border-gray-200 dark:border-slate-700">
                  <CardContent className="p-6">
                    <div className="flex items-start justify-between">
                      <div className="flex items-start gap-4">
                        <Skeleton className="h-12 w-12 rounded-lg" />
                        <div className="space-y-2">
                          <Skeleton className="h-5 w-48" />
                          <Skeleton className="h-4 w-64" />
                          <div className="flex gap-4">
                            <Skeleton className="h-4 w-20" />
                            <Skeleton className="h-4 w-16" />
                            <Skeleton className="h-4 w-16" />
                          </div>
                        </div>
                      </div>
                      <Skeleton className="h-10 w-24" />
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </>
        ) : (
          <>
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Reports</h1>
          <p className="text-gray-500 dark:text-slate-400 mt-1">Download and manage your analytics reports</p>
        </div>

        {/* Filter Buttons */}
        <div className="flex gap-2 flex-wrap">
          {['All', 'Sales', 'Customer', 'Forecast', 'Marketing'].map((type) => (
            <button
              key={type}
              onClick={() => setFilter(type)}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                filter === type
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 dark:bg-slate-800 text-gray-700 dark:text-slate-300 hover:bg-gray-200 dark:hover:bg-slate-700'
              }`}
            >
              {type}
            </button>
          ))}
        </div>

        {/* Reports List */}
        <div className="space-y-4">
          {filteredReports.map((report) => (
            <Card key={report.id} className="bg-white dark:bg-slate-800 border-gray-200 dark:border-slate-700">
              <CardContent className="p-6">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-4">
                    <div className="p-3 bg-blue-600/20 rounded-lg">
                      <FileText className="h-6 w-6 text-blue-600 dark:text-blue-400" />
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{report.title}</h3>
                      <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">{report.description}</p>
                      <div className="flex items-center gap-4 mt-3 text-sm text-gray-500 dark:text-slate-500">
                        <span className="flex items-center gap-1">
                          <Calendar className="h-4 w-4" />
                          {report.date}
                        </span>
                        <span className="flex items-center gap-1">
                          <HardDrive className="h-4 w-4" />
                          {report.size}
                        </span>
                        <span className="px-2 py-0.5 bg-gray-200 dark:bg-slate-700 rounded text-xs text-gray-700 dark:text-slate-300">
                          {report.type}
                        </span>
                      </div>
                    </div>
                  </div>
                  <Button
                    onClick={() => handleDownload(report)}
                    className="flex items-center gap-2"
                  >
                    <Download className="h-4 w-4" />
                    Download
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
};
