# React Analytics Dashboard Documentation

## Overview

The React Analytics Dashboard is a premium SaaS-style analytics dashboard with a dark theme, built with React, TypeScript, Tailwind CSS, and Recharts. It provides comprehensive analytics for sales, customers, demand forecasting, products, marketing, supply chain, and AI explainability.

## Project Structure

```
frontend/src/
├── components/dashboard/
│   ├── DashboardLayout.tsx              # Main layout with sidebar navigation
│   ├── kpi/
│   │   └── KPICard.tsx                  # Reusable KPI card component
│   └── charts/
│       ├── RevenueChart.tsx             # Line chart for revenue trends
│       ├── ForecastChart.tsx            # Area chart for demand forecasts
│       ├── SegmentationChart.tsx        # Pie chart for customer segments
│       └── SentimentChart.tsx           # Bar chart for sentiment analysis
└── pages/dashboard/
    ├── Overview.tsx                     # Overview page with key metrics
    ├── SalesAnalytics.tsx               # Sales analytics page
    ├── CustomerIntelligence.tsx         # Customer intelligence page
    ├── DemandForecasting.tsx            # Demand forecasting page
    ├── ProductPerformance.tsx           # Product performance page
    ├── MarketingROI.tsx                 # Marketing ROI page
    ├── SupplyChain.tsx                 # Supply chain page
    └── AIExplainability.tsx             # AI explainability page
```

## Features

### Core Features
- **Dark Theme**: Premium dark theme with slate color palette
- **Responsive Design**: Fully responsive layout optimized for mobile, tablet, and desktop
- **Sidebar Navigation**: Collapsible sidebar with navigation links
- **KPI Cards**: Reusable KPI cards with trend indicators and icons
- **Interactive Charts**: Recharts-based visualizations with tooltips and legends
- **TypeScript**: Full TypeScript support for type safety
- **Tailwind CSS**: Utility-first CSS framework for styling

### Dashboard Pages

#### 1. Overview
- Key performance indicators (KPIs)
- Revenue trend chart
- Customer segmentation chart
- Quick overview of all metrics

#### 2. Sales Analytics
- Total revenue and growth metrics
- Average order value
- Sales growth rate
- Target achievement
- Annual revenue trend chart

#### 3. Customer Intelligence
- Total customers and active customers
- Retention rate
- Average lifetime value
- Customer segments distribution

#### 4. Demand Forecasting
- Forecast accuracy metrics
- Predicted demand
- Confidence scores
- Forecast variance
- 8-week demand forecast with confidence intervals

#### 5. Product Performance
- Total products count
- Top performers
- Average rating
- Low stock items
- Product revenue trend

#### 6. Marketing ROI
- Total ROI
- Marketing spend
- Conversion rate
- Campaign reach
- Campaign sentiment analysis

#### 7. Supply Chain
- Inventory turnover
- On-time delivery rate
- Lead time
- Stockouts
- Inventory value trend

#### 8. AI Explainability
- Models explained count
- Average confidence
- Explanations generated
- Trust score
- SHAP values visualization
- Model confidence display
- Trust score calculator

## Components

### KPICard Component

Reusable KPI card for displaying key performance indicators.

**Props:**
- `title`: Card title
- `value`: KPI value
- `change`: Change percentage or absolute value
- `changeType`: 'percentage' | 'absolute'
- `icon`: Optional icon
- `trend`: 'up' | 'down' | 'neutral'
- `description`: Optional description

**Usage:**
```tsx
<KPICard
  title="Total Revenue"
  value="$328,000"
  change={12.5}
  trend="up"
  description="vs last month"
  icon={<DollarSign className="h-5 w-5" />}
/>
```

### RevenueChart Component

Line chart for displaying revenue trends over time.

**Props:**
- `data`: Array of data points with name, revenue, and optional target
- `title`: Chart title

**Usage:**
```tsx
<RevenueChart 
  data={[
    { name: 'Jan', revenue: 45000, target: 40000 },
    { name: 'Feb', revenue: 52000, target: 45000 }
  ]} 
  title="Revenue Trend" 
/>
```

### ForecastChart Component

Area chart for displaying demand forecasts with confidence intervals.

**Props:**
- `data`: Array of data points with forecast, lower, upper, and optional actual
- `title`: Chart title

**Usage:**
```tsx
<ForecastChart 
  data={[
    { name: 'Week 1', forecast: 1200, lower: 1100, upper: 1300, actual: 1150 }
  ]} 
  title="Demand Forecast" 
/>
```

### SegmentationChart Component

Pie chart for displaying customer segmentation.

**Props:**
- `data`: Array of data points with name, value, and color
- `title`: Chart title

**Usage:**
```tsx
<SegmentationChart 
  data={[
    { name: 'High Value', value: 35, color: '#3b82f6' }
  ]} 
  title="Customer Segments" 
/>
```

### SentimentChart Component

Bar chart for displaying sentiment analysis results.

**Props:**
- `data`: Array of data points with name, positive, neutral, negative
- `title`: Chart title

**Usage:**
```tsx
<SentimentChart 
  data={[
    { name: 'Email Campaign', positive: 65, neutral: 25, negative: 10 }
  ]} 
  title="Sentiment Analysis" 
/>
```

### DashboardLayout Component

Main layout component with sidebar navigation.

**Features:**
- Collapsible sidebar (mobile)
- Responsive navigation
- User profile section
- Dark theme styling

**Usage:**
```tsx
<DashboardLayout>
  <YourPageContent />
</DashboardLayout>
```

## Routing

The dashboard uses React Router for navigation:

```tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';

<BrowserRouter>
  <Routes>
    <Route path="/dashboard/overview" element={<Overview />} />
    <Route path="/dashboard/sales" element={<SalesAnalytics />} />
    <Route path="/dashboard/customers" element={<CustomerIntelligence />} />
    <Route path="/dashboard/forecast" element={<DemandForecasting />} />
    <Route path="/dashboard/products" element={<ProductPerformance />} />
    <Route path="/dashboard/marketing" element={<MarketingROI />} />
    <Route path="/dashboard/supply-chain" element={<SupplyChain />} />
    <Route path="/dashboard/ai" element={<AIExplainability />} />
  </Routes>
</BrowserRouter>
```

## Styling

### Dark Theme

The dashboard uses a dark theme with the Tailwind CSS slate color palette:

- Background: `bg-slate-950`
- Cards: `bg-slate-800`
- Borders: `border-slate-700`
- Text: `text-white`, `text-slate-300`, `text-slate-400`
- Accents: `blue-600`, `green-400`, `red-400`, `yellow-400`

### Responsive Design

The dashboard is fully responsive with:
- Mobile-first approach
- Collapsible sidebar on mobile
- Grid layouts that adapt to screen size
- Responsive chart containers

## Dependencies

Required packages:

```json
{
  "react": "^18.0.0",
  "react-dom": "^18.0.0",
  "react-router-dom": "^6.0.0",
  "typescript": "^5.0.0",
  "tailwindcss": "^3.0.0",
  "recharts": "^2.8.0",
  "lucide-react": "^0.300.0"
}
```

Install dependencies:
```bash
npm install react react-dom react-router-dom typescript tailwindcss recharts lucide-react
```

## Configuration

### Tailwind CSS

Ensure Tailwind CSS is configured in `tailwind.config.js`:

```js
module.exports = {
  content: [
    './src/**/*.{js,jsx,ts,tsx}',
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
```

### TypeScript

Ensure TypeScript is configured in `tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "jsx": "react-jsx",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

## Running the Dashboard

### Development Mode

```bash
npm run dev
```

### Production Build

```bash
npm run build
```

### Preview Production Build

```bash
npm run preview
```

## Customization

### Adding New Pages

1. Create a new page component in `src/pages/dashboard/`
2. Add the route to the routing configuration
3. Add the navigation link to `DashboardLayout.tsx`

### Adding New Charts

1. Create a new chart component in `src/components/dashboard/charts/`
2. Use Recharts components for visualization
3. Style with Tailwind CSS classes
4. Add dark theme styling

### Customizing Colors

Modify the color palette in Tailwind config or use custom Tailwind classes:

```tsx
<div className="bg-slate-800 border-slate-700 text-white">
  {/* Content */}
</div>
```

## Performance Considerations

1. **Chart Optimization**: Use `ResponsiveContainer` for responsive charts
2. **Code Splitting**: Use React.lazy() for lazy loading pages
3. **Memoization**: Use React.memo() for expensive components
4. **Virtual Scrolling**: Consider virtual scrolling for large data sets
5. **Image Optimization**: Optimize images and icons

## Accessibility

The dashboard follows accessibility best practices:
- Semantic HTML elements
- ARIA labels where needed
- Keyboard navigation support
- Color contrast compliance
- Screen reader friendly

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Troubleshooting

### Common Issues

**Issue**: Charts not rendering
- **Solution**: Ensure Recharts is installed and data is in correct format

**Issue**: Sidebar not collapsing on mobile
- **Solution**: Check state management and CSS classes

**Issue**: Dark theme not applying
- **Solution**: Ensure Tailwind CSS is configured and classes are correct

**Issue**: TypeScript errors
- **Solution**: Ensure all dependencies are installed and types are correct

## Best Practices

1. **Component Reusability**: Create reusable components for common patterns
2. **Type Safety**: Use TypeScript for type safety
3. **Responsive Design**: Test on multiple screen sizes
4. **Performance**: Optimize charts and data loading
5. **Accessibility**: Follow accessibility guidelines
6. **Code Organization**: Keep components organized and modular
7. **Error Handling**: Implement proper error handling
8. **Testing**: Write tests for critical components

## Version History

- **v1.0.0** - Initial release with all dashboard pages and components
