/**
 * Product Routes
 * Route definitions for product intelligence endpoints.
 */

import { Module } from '@nestjs/common';
import { ProductController } from './product.controller';
import { ProductService } from './product.service';

@Module({
  controllers: [ProductController],
  providers: [ProductService],
  exports: [ProductService]
})
export class ProductModule {}

/**
 * Route definitions for product intelligence API
 * 
 * Endpoints:
 * 
 * GET /api/products/:productId/features
 *   Get product features for a specific product
 * 
 * GET /api/products/features/all
 *   Get all product features
 * 
 * GET /api/products/ranking/top?criteria=revenue_contribution&limit=10
 *   Get top products by criteria
 * 
 * GET /api/products/ranking/underperforming?criteria=sales_velocity&limit=10
 *   Get underperforming products
 * 
 * GET /api/products/ranking/fast-moving?velocityThreshold=10&limit=10
 *   Get fast moving products
 * 
 * GET /api/products/ranking/slow-moving?velocityThreshold=1&limit=10
 *   Get slow moving products
 * 
 * GET /api/products/:productId/lifecycle
 *   Get product lifecycle stage
 * 
 * GET /api/products/ranking/report
 *   Get product ranking report
 * 
 * GET /api/products/search?minRating=4&maxReturnRate=0.1&minGrowthRate=5
 *   Search products by criteria
 */
