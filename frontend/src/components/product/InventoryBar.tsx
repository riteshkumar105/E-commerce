/**
 * InventoryBar Component
 * Displays inventory level with progress bar and status indicators.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { AlertTriangle, CheckCircle, Package } from 'lucide-react';

interface InventoryBarProps {
  product: {
    product_id: string;
    product_name?: string;
    sales_velocity: number;
    total_quantity?: number;
    stock_level?: number;
  };
}

export const InventoryBar: React.FC<InventoryBarProps> = ({ product }) => {
  const getInventoryStatus = (velocity: number, stock?: number) => {
    if (!stock) return { status: 'Unknown', color: 'bg-gray-500', icon: Package };
    
    const daysOfStock = stock / (velocity || 1);
    
    if (daysOfStock < 7) return { status: 'Critical', color: 'bg-red-500', icon: AlertTriangle };
    if (daysOfStock < 14) return { status: 'Low', color: 'bg-orange-500', icon: AlertTriangle };
    if (daysOfStock < 30) return { status: 'Moderate', color: 'bg-yellow-500', icon: Package };
    return { status: 'Healthy', color: 'bg-green-500', icon: CheckCircle };
  };

  const inventoryStatus = getInventoryStatus(product.sales_velocity, product.stock_level);
  const stockPercentage = product.stock_level ? Math.min((product.stock_level / product.total_quantity) * 100, 100) : 0;

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            {product.product_name || product.product_id}
          </CardTitle>
          <Badge className={inventoryStatus.color}>
            {inventoryStatus.status}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-2">
            <inventoryStatus.icon className="h-4 w-4 text-muted-foreground" />
            <span className="text-muted-foreground">Stock Level</span>
          </div>
          <span className="font-medium">{product.stock_level || 0} units</span>
        </div>
        
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>Inventory</span>
            <span>{stockPercentage.toFixed(0)}%</span>
          </div>
          <Progress value={stockPercentage} className="h-2" />
        </div>

        <div className="flex items-center justify-between text-sm">
          <span className="text-muted-foreground">Sales Velocity</span>
          <span className="font-medium">{product.sales_velocity.toFixed(2)}/day</span>
        </div>
      </CardContent>
    </Card>
  );
};
