/**
 * LifecycleStage Component
 * Displays product lifecycle stage with visual timeline and indicators.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Rocket, TrendingUp, Award, TrendingDown } from 'lucide-react';

interface LifecycleStageProps {
  product: {
    product_id: string;
    product_name?: string;
    growth_rate: number;
    sales_velocity: number;
    total_revenue: number;
  };
}

export const LifecycleStage: React.FC<LifecycleStageProps> = ({ product }) => {
  const getLifecycleStage = (growthRate: number, salesVelocity: number) => {
    if (growthRate > 20 && salesVelocity < 10) {
      return { 
        stage: 'Introduction', 
        color: 'bg-blue-500', 
        icon: Rocket,
        description: 'New product with high growth potential'
      };
    }
    if (growthRate > 10 && salesVelocity >= 10) {
      return { 
        stage: 'Growth', 
        color: 'bg-green-500', 
        icon: TrendingUp,
        description: 'Rapidly growing with strong sales'
      };
    }
    if (growthRate >= 0 && growth_rate <= 10 && salesVelocity >= 10) {
      return { 
        stage: 'Maturity', 
        color: 'bg-yellow-500', 
        icon: Award,
        description: 'Established product with stable sales'
      };
    }
    if (growthRate < 0) {
      return { 
        stage: 'Decline', 
        color: 'bg-red-500', 
        icon: TrendingDown,
        description: 'Declining sales, needs attention'
      };
    }
    return { 
      stage: 'Unknown', 
      color: 'bg-gray-500', 
      icon: Award,
      description: 'Lifecycle stage unknown'
    };
  };

  const lifecycle = getLifecycleStage(product.growth_rate, product.sales_velocity);
  const LifecycleIcon = lifecycle.icon;

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(value);
  };

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-start">
          <div>
            <CardTitle className="text-sm font-medium">
              {product.product_name || product.product_id}
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-1">
              {lifecycle.description}
            </p>
          </div>
          <Badge className={lifecycle.color}>
            {lifecycle.stage}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-3 p-3 bg-muted rounded">
          <div className={`p-2 rounded ${lifecycle.color}`}>
            <LifecycleIcon className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="font-semibold">{lifecycle.stage}</div>
            <div className="text-xs text-muted-foreground">Lifecycle Stage</div>
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Growth Rate</span>
            <span className={`font-medium ${product.growth_rate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
              {product.growth_rate.toFixed(1)}%
            </span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Sales Velocity</span>
            <span className="font-medium">{product.sales_velocity.toFixed(2)}/day</span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Total Revenue</span>
            <span className="font-medium">{formatCurrency(product.total_revenue)}</span>
          </div>
        </div>

        <div className="pt-2 border-t">
          <div className="text-xs text-muted-foreground">
            Stage Timeline
          </div>
          <div className="flex items-center gap-1 mt-2">
            <div className={`h-2 flex-1 rounded ${lifecycle.stage === 'Introduction' ? lifecycle.color : 'bg-gray-200'}`} />
            <div className={`h-2 flex-1 rounded ${lifecycle.stage === 'Growth' ? lifecycle.color : 'bg-gray-200'}`} />
            <div className={`h-2 flex-1 rounded ${lifecycle.stage === 'Maturity' ? lifecycle.color : 'bg-gray-200'}`} />
            <div className={`h-2 flex-1 rounded ${lifecycle.stage === 'Decline' ? lifecycle.color : 'bg-gray-200'}`} />
          </div>
          <div className="flex justify-between text-xs text-muted-foreground mt-1">
            <span>Intro</span>
            <span>Growth</span>
            <span>Maturity</span>
            <span>Decline</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
