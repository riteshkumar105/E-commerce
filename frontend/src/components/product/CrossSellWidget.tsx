/**
 * CrossSellWidget Component
 * Displays cross-sell recommendations with product similarity scores.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ShoppingCart, TrendingUp, Star } from 'lucide-react';

interface CrossSellWidgetProps {
  product: {
    product_id: string;
    product_name?: string;
    cross_sell_products?: Array<{
      product_id: string;
      product_name: string;
      similarity_score: number;
      purchase_frequency: number;
      average_rating: number;
    }>;
  };
}

export const CrossSellWidget: React.FC<CrossSellWidgetProps> = ({ product }) => {
  const formatPercentage = (value: number) => {
    return `${(value * 100).toFixed(0)}%`;
  };

  const crossSellProducts = product.cross_sell_products || [];

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            Cross-Sell Recommendations
          </CardTitle>
          <Badge variant="secondary">
            {crossSellProducts.length} products
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {crossSellProducts.length === 0 ? (
          <div className="text-center py-4 text-muted-foreground text-sm">
            No cross-sell recommendations available
          </div>
        ) : (
          crossSellProducts.slice(0, 5).map((relatedProduct, index) => (
            <div
              key={relatedProduct.product_id}
              className="flex items-center justify-between p-3 bg-muted rounded hover:bg-muted/80 transition-colors"
            >
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm truncate">
                  {relatedProduct.product_name}
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <div className="flex items-center gap-1 text-xs text-muted-foreground">
                    <TrendingUp className="h-3 w-3" />
                    <span>{formatPercentage(relatedProduct.similarity_score)} match</span>
                  </div>
                  <div className="flex items-center gap-1 text-xs text-muted-foreground">
                    <Star className="h-3 w-3 fill-yellow-500 text-yellow-500" />
                    <span>{relatedProduct.average_rating.toFixed(1)}</span>
                  </div>
                </div>
              </div>
              <Button size="sm" variant="ghost" className="ml-2">
                <ShoppingCart className="h-4 w-4" />
              </Button>
            </div>
          ))
        )}

        {crossSellProducts.length > 5 && (
          <Button variant="outline" className="w-full" size="sm">
            View All {crossSellProducts.length} Recommendations
          </Button>
        )}
      </CardContent>
    </Card>
  );
};
