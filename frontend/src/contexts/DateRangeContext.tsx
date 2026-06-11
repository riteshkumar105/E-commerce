/**
 * Date Range Context
 * Provides the selected date range to all dashboard pages for data filtering.
 */

import React, { createContext, useContext, useState, ReactNode } from 'react';

interface DateRangeContextType {
  dateRange: string;
  setDateRange: (range: string) => void;
}

const DateRangeContext = createContext<DateRangeContextType | undefined>(undefined);

export const DateRangeProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [dateRange, setDateRange] = useState('30 days');

  return (
    <DateRangeContext.Provider value={{ dateRange, setDateRange }}>
      {children}
    </DateRangeContext.Provider>
  );
};

export const useDateRange = () => {
  const context = useContext(DateRangeContext);
  if (context === undefined) {
    throw new Error('useDateRange must be used within a DateRangeProvider');
  }
  return context;
};
