/**
 * ReturnRateWidget Component
 * Displays return rate with visual indicators and trend analysis.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { TrendingUp, TrendingDown, AlertCircle, CheckCircle2 } from 'lucide-react';

interface ReturnRateWidgetProps {
  product: {
    product_id: string;
    product_name?: string;
    return_rate: number;
    total_orders: number;
    returned_orders: number;
  };
}

export const ReturnRateWidget: React.FC<ReturnRateWidgetProps> = ({ product }) => {
  const getReturnStatus = (rate: number) => {
    if (rate < 0.05) return { status: 'Excellent', color: 'bg-green-500', icon: CheckCircle2 };
    if (rate < 0.10) return { status: 'Good', color: 'bg-blue-500', icon: CheckCircle2 };
    if (rate < 0.20) return { status: 'Moderate', color: 'bg-yellow-500', icon: AlertCircle };
    return { status: 'High', color: 'bg-red-500', icon: AlertCircle };
  };

  const returnStatus = getReturnStatus(product.return_rate);
  const returnPercentage = product.return_rate * 100;

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            {product.product_name || product.product_id}
          </CardTitle>
          <Badge className={returnStatus.color}>
            {returnStatus.status}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-2">
            <returnStatus.icon className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Return Rate</span>
          </div>
          <span className={`font-semibold ${product.return_rate > 0.1 ? 'text-red-600' : 'text-green-600'}`}>
            {returnPercentage.toFixed(1)}%
          </span>
        </div>
        
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>Rate</span>
            <span>{returnPercentage.toFixed(0)}%</span>
          </div>
          <Progress value={returnPercentage} className="h-2" />
        </div>

        <div className="grid grid-cols-2 gap-3 pt-2">
          <div className="text-center p-2 bg-muted rounded">
            <div className="text-lg font-semibold">{product.total_orders}</div>
            <div className="text-xs text-muted-foreground">Total Orders</div>
          </div>
          <div className="text-center p-2 bg-muted rounded">
            <div className="text-lg font-semibold text-red-600">{product.returned_orders}</div>
            <div className="text-xs text-muted-foreground">Returned</div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
