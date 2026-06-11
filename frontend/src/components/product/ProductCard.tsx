/**
 * ProductCard Component
 * Displays product information with key metrics and intelligence features.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { TrendingUp, TrendingDown, Star, Package, DollarSign } from 'lucide-react';

interface ProductCardProps {
  product: {
    product_id: string;
    product_name?: string;
    sales_velocity: number;
    return_rate: number;
    popularity_score: number;
    growth_rate: number;
    average_rating: number;
    total_revenue: number;
    revenue_contribution: number;
  };
  onClick?: () => void;
}

export const ProductCard: React.FC<ProductCardProps> = ({ product, onClick }) => {
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(value);
  };

  const formatPercentage = (value: number) => {
    return `${value.toFixed(1)}%`;
  };

  const getLifecycleStage = (growthRate: number, salesVelocity: number) => {
    if (growthRate > 20 && salesVelocity < 10) return { stage: 'Introduction', color: 'bg-blue-500' };
    if (growthRate > 10 && salesVelocity >= 10) return { stage: 'Growth', color: 'bg-green-500' };
    if (growthRate >= 0 && growthRate <= 10 && salesVelocity >= 10) return { stage: 'Maturity', color: 'bg-yellow-500' };
    if (growthRate < 0) return { stage: 'Decline', color: 'bg-red-500' };
    return { stage: 'Unknown', color: 'bg-gray-500' };
  };

  const lifecycle = getLifecycleStage(product.growth_rate, product.sales_velocity);

  return (
    <Card 
      className="hover:shadow-lg transition-shadow cursor-pointer"
      onClick={onClick}
    >
      <CardHeader className="pb-3">
        <div className="flex justify-between items-start">
          <div>
            <CardTitle className="text-lg font-semibold">
              {product.product_name || product.product_id}
            </CardTitle>
            <CardDescription className="text-sm">
              ID: {product.product_id}
            </CardDescription>
          </div>
          <Badge className={lifecycle.color}>
            {lifecycle.stage}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Revenue */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <DollarSign className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm text-muted-foreground">Revenue</span>
          </div>
          <span className="font-semibold">{formatCurrency(product.total_revenue)}</span>
        </div>

        {/* Sales Velocity */}
        <div className="space-y-1">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-2">
              <Package className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Sales Velocity</span>
            </div>
            <span className="font-medium">{product.sales_velocity.toFixed(2)}/day</span>
          </div>
          <Progress value={Math.min(product.sales_velocity * 10, 100)} className="h-2" />
        </div>

        {/* Growth Rate */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {product.growth_rate >= 0 ? (
              <TrendingUp className="h-4 w-4 text-green-500" />
            ) : (
              <TrendingDown className="h-4 w-4 text-red-500" />
            )}
            <span className="text-sm text-muted-foreground">Growth Rate</span>
          </div>
          <span className={`font-medium ${product.growth_rate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
            {formatPercentage(product.growth_rate)}
          </span>
        </div>

        {/* Rating */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Star className="h-4 w-4 text-yellow-500 fill-yellow-500" />
            <span className="text-sm text-muted-foreground">Rating</span>
          </div>
          <span className="font-medium">{product.average_rating.toFixed(1)}/5.0</span>
        </div>

        {/* Return Rate */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">Return Rate</span>
          </div>
          <span className={`font-medium ${product.return_rate > 0.1 ? 'text-red-600' : 'text-green-600'}`}>
            {formatPercentage(product.return_rate)}
          </span>
        </div>

        {/* Revenue Contribution */}
        <div className="pt-2 border-t">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Revenue Contribution</span>
            <span className="font-semibold">{formatPercentage(product.revenue_contribution)}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
