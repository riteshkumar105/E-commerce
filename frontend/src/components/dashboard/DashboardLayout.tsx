/**
 * Dashboard Layout Component
 * Main layout for the analytics dashboard with dark theme.
 */

import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useDateRange } from '../../contexts/DateRangeContext';
import { 
  LayoutDashboard, 
  TrendingUp, 
  Users, 
  Package, 
  BarChart3, 
  Target, 
  Truck, 
  Brain,
  Menu,
  X,
  Search,
  Sun,
  Moon,
  Bell,
  ChevronLeft,
  ChevronRight,
  Settings,
  FileText,
  AlertTriangle,
  TrendingUp as TrendUpIcon,
  RefreshCw,
  Activity
} from 'lucide-react';

interface DashboardLayoutProps {
  children: React.ReactNode;
}

const navigationGroups = [
  {
    title: 'Analytics',
    items: [
      { name: 'Overview', href: '/dashboard/overview', icon: LayoutDashboard },
      { name: 'Sales Analytics', href: '/dashboard/sales', icon: TrendingUp },
      { name: 'Customer Intelligence', href: '/dashboard/customers', icon: Users },
      { name: 'Demand Forecasting', href: '/dashboard/forecast', icon: BarChart3 },
    ],
  },
  {
    title: 'Operations',
    items: [
      { name: 'Product Performance', href: '/dashboard/products', icon: Package },
      { name: 'Marketing ROI', href: '/dashboard/marketing', icon: Target },
      { name: 'Supply Chain', href: '/dashboard/supply-chain', icon: Truck },
      { name: 'AI Explainability', href: '/dashboard/ai', icon: Brain },
    ],
  },
  {
    title: 'System',
    items: [
      { name: 'Reports', href: '/dashboard/reports', icon: FileText },
      { name: 'Settings', href: '/dashboard/settings', icon: Settings },
    ],
  },
];

const notifications = [
  { id: 1, icon: AlertTriangle, message: 'Low stock alert: Wireless Headphones', time: '2 min ago', read: false },
  { id: 2, icon: TrendUpIcon, message: 'New order spike detected', time: '15 min ago', read: false },
  { id: 3, icon: RefreshCw, message: 'Demand forecast model retrained', time: '1 hour ago', read: false },
  { id: 4, icon: Activity, message: 'Churn risk increased by 5%', time: '2 hours ago', read: true },
  { id: 5, icon: BarChart3, message: 'Forecast updated for Q3', time: '3 hours ago', read: true },
];

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [darkMode, setDarkMode] = useState(true);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const { dateRange, setDateRange } = useDateRange();
  const [currentTime, setCurrentTime] = useState(new Date());
  const location = useLocation();

  useEffect(() => {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light') {
      setDarkMode(false);
      document.documentElement.classList.remove('dark');
      document.documentElement.classList.add('light');
    } else {
      setDarkMode(true);
      document.documentElement.classList.add('dark');
    }
  }, []);

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const toggleTheme = () => {
    const newMode = !darkMode;
    setDarkMode(newMode);
    localStorage.setItem('theme', newMode ? 'dark' : 'light');
    if (newMode) {
      document.documentElement.classList.add('dark');
      document.documentElement.classList.remove('light');
    } else {
      document.documentElement.classList.remove('dark');
      document.documentElement.classList.add('light');
    }
  };

  const getPageName = () => {
    const path = location.pathname;
    for (const group of navigationGroups) {
      for (const item of group.items) {
        if (item.href === path) return item.name;
      }
    }
    return 'Dashboard';
  };

  const filteredPages = navigationGroups
    .flatMap(g => g.items)
    .filter(item => 
      item.name.toLowerCase().includes(searchQuery.toLowerCase())
    );

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-slate-950">
      {/* Mobile sidebar backdrop */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Notifications Panel */}
      {notificationsOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" onClick={() => setNotificationsOpen(false)}>
          <div className="absolute inset-0 bg-black/50" />
        </div>
      )}
      <div className={`fixed top-0 right-0 z-50 h-full w-80 bg-white dark:bg-slate-800 border-l border-gray-200 dark:border-slate-700 transform transition-transform duration-300 ease-in-out ${notificationsOpen ? 'translate-x-0' : 'translate-x-full'}`}>
        <div className="p-6 border-b border-gray-200 dark:border-slate-700 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Notifications</h2>
          <button onClick={() => setNotificationsOpen(false)} className="text-gray-500 dark:text-slate-400 hover:text-gray-900 dark:hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="p-4 space-y-3 overflow-y-auto h-full pb-20">
          {notifications.map((notification) => (
            <div key={notification.id} className={`p-4 rounded-lg ${notification.read ? 'bg-gray-100 dark:bg-slate-700/50' : 'bg-gray-100 dark:bg-slate-700'} hover:bg-gray-200 dark:hover:bg-slate-600 transition-colors cursor-pointer`}>
              <div className="flex items-start gap-3">
                <notification.icon className={`h-5 w-5 ${notification.read ? 'text-gray-500 dark:text-slate-400' : 'text-blue-500 dark:text-blue-400'}`} />
                <div className="flex-1">
                  <p className={`text-sm ${notification.read ? 'text-gray-600 dark:text-slate-400' : 'text-gray-900 dark:text-white'}`}>{notification.message}</p>
                  <p className="text-xs text-gray-500 dark:text-slate-500 mt-1">{notification.time}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Sidebar */}
      <aside className={`
        fixed top-0 left-0 z-50 h-full bg-white dark:bg-slate-900 border-r border-gray-200 dark:border-slate-800
        transform transition-all duration-300 ease-in-out
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        ${sidebarCollapsed ? 'w-16' : 'w-64'}
        lg:translate-x-0
      `}>
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-slate-800">
            {!sidebarCollapsed && <h1 className="text-lg font-bold text-gray-900 dark:text-white">Analytics</h1>}
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-gray-500 dark:text-slate-400 hover:text-gray-900 dark:hover:text-white"
            >
              <X className="h-6 w-6" />
            </button>
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="hidden lg:block text-gray-500 dark:text-slate-400 hover:text-gray-900 dark:hover:text-white ml-auto"
            >
              {sidebarCollapsed ? <ChevronRight className="h-5 w-5" /> : <ChevronLeft className="h-5 w-5" />}
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-2 overflow-y-auto">
            {navigationGroups.map((group) => (
              <div key={group.title} className="mb-6">
                {!sidebarCollapsed && (
                  <h3 className="px-4 mb-2 text-xs font-semibold text-gray-500 dark:text-slate-500 uppercase tracking-wider">
                    {group.title}
                  </h3>
                )}
                {group.items.map((item) => {
                  const isActive = location.pathname === item.href;
                  return (
                    <Link
                      key={item.name}
                      to={item.href}
                      className={`
                        flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative
                        ${isActive 
                          ? 'text-gray-900 dark:text-white' 
                          : 'text-gray-700 dark:text-slate-300 hover:bg-gray-100 dark:hover:bg-slate-800 hover:text-gray-900 dark:hover:text-white'
                        }
                      `}
                      onClick={() => setSidebarOpen(false)}
                    >
                      {isActive && (
                        <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-8 bg-blue-600 rounded-r" />
                      )}
                      <item.icon className="h-5 w-5 flex-shrink-0" />
                      {!sidebarCollapsed && <span className="text-sm">{item.name}</span>}
                    </Link>
                  );
                })}
              </div>
            ))}
          </nav>

          {/* User section */}
          <div className="p-4 border-t border-gray-200 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center text-white font-semibold flex-shrink-0">
                AK
              </div>
              {!sidebarCollapsed && (
                <div className="min-w-0">
                  <div className="text-sm font-medium text-gray-900 dark:text-white truncate">Arjun Kumar</div>
                  <div className="text-xs text-gray-500 dark:text-slate-400 truncate">Admin</div>
                </div>
              )}
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className={`transition-all duration-300 ${sidebarCollapsed ? 'lg:pl-16' : 'lg:pl-64'}`}>
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-white/80 dark:bg-slate-900/80 backdrop-blur-sm border-b border-gray-200 dark:border-slate-800">
          <div className="flex items-center justify-between px-6 py-4">
            <div className="flex items-center gap-4">
              <button
                onClick={() => setSidebarOpen(true)}
                className="lg:hidden text-gray-500 dark:text-slate-400 hover:text-gray-900 dark:hover:text-white"
              >
                <Menu className="h-6 w-6" />
              </button>
              <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                {getPageName()}
              </h1>
            </div>

            <div className="flex items-center gap-4">
              {/* Date Range Filter */}
              <div className="hidden md:flex items-center gap-2">
                {['7 days', '30 days', '90 days', '1 Year'].map((range) => (
                  <button
                    key={range}
                    onClick={() => setDateRange(range)}
                    className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                      dateRange === range
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-100 dark:bg-slate-800 text-gray-700 dark:text-slate-300 hover:bg-gray-200 dark:hover:bg-slate-700'
                    }`}
                  >
                    {range}
                  </button>
                ))}
              </div>

              {/* Search */}
              <div className="relative">
                <input
                  type="text"
                  placeholder="Search..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onFocus={() => setSearchOpen(true)}
                  onBlur={() => setTimeout(() => setSearchOpen(false), 200)}
                  className="w-48 pl-10 pr-4 py-2 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-600 bg-gray-100 dark:bg-slate-800 border-gray-200 dark:border-slate-700 text-gray-900 dark:text-white"
                />
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500 dark:text-slate-400" />
                {searchOpen && searchQuery && filteredPages.length > 0 && (
                  <div className="absolute top-full left-0 right-0 mt-2 rounded-lg shadow-lg py-2 z-50 bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700">
                    {filteredPages.map((page) => (
                      <Link
                        key={page.href}
                        to={page.href}
                        className="flex items-center gap-3 px-4 py-2 hover:bg-gray-100 dark:hover:bg-slate-700 transition-colors text-gray-900 dark:text-white"
                        onClick={() => setSearchQuery('')}
                      >
                        <page.icon className="h-4 w-4" />
                        <span className="text-sm">{page.name}</span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              {/* Theme Toggle */}
              <button
                onClick={toggleTheme}
                className="p-2 rounded-lg transition-colors bg-gray-100 dark:bg-slate-800 text-gray-700 dark:text-slate-300 hover:bg-gray-200 dark:hover:bg-slate-700"
              >
                {darkMode ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
              </button>

              {/* Notifications */}
              <div className="relative">
                <button
                  onClick={() => setNotificationsOpen(!notificationsOpen)}
                  className="p-2 rounded-lg transition-colors bg-gray-100 dark:bg-slate-800 text-gray-700 dark:text-slate-300 hover:bg-gray-200 dark:hover:bg-slate-700"
                >
                  <Bell className="h-5 w-5" />
                  {notifications.filter(n => !n.read).length > 0 && (
                    <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
                  )}
                </button>
              </div>

              {/* Clock */}
              <div className="hidden md:flex items-center gap-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse-slow" />
                <span className="text-sm text-gray-600 dark:text-slate-400">
                  {currentTime.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                </span>
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-6">
          {children}
        </main>
      </div>
    </div>
  );
};
