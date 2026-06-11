import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { DateRangeProvider } from './contexts/DateRangeContext';
import { Login } from './pages/auth/Login';
import { Overview } from './pages/dashboard/Overview';
import { SalesAnalytics } from './pages/dashboard/SalesAnalytics';
import { CustomerIntelligence } from './pages/dashboard/CustomerIntelligence';
import { DemandForecasting } from './pages/dashboard/DemandForecasting';
import { ProductPerformance } from './pages/dashboard/ProductPerformance';
import { MarketingROI } from './pages/dashboard/MarketingROI';
import { SupplyChain } from './pages/dashboard/SupplyChain';
import { AIExplainability } from './pages/dashboard/AIExplainability';
import { Reports } from './pages/dashboard/Reports';
import { Settings } from './pages/dashboard/Settings';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/dashboard/*" element={
          <DateRangeProvider>
            <Routes>
              <Route path="/overview" element={<Overview />} />
              <Route path="/sales" element={<SalesAnalytics />} />
              <Route path="/customers" element={<CustomerIntelligence />} />
              <Route path="/forecast" element={<DemandForecasting />} />
              <Route path="/products" element={<ProductPerformance />} />
              <Route path="/marketing" element={<MarketingROI />} />
              <Route path="/supply-chain" element={<SupplyChain />} />
              <Route path="/ai" element={<AIExplainability />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </DateRangeProvider>
        } />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
