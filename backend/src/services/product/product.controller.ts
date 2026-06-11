/**
 * Product Controller
 * Controller for product intelligence endpoints.
 */

import { Controller, Get, Query, Param, HttpException, HttpStatus } from '@nestjs/common';
import { ProductService } from './product.service';

@Controller('api/products')
export class ProductController {
  constructor(private readonly productService: ProductService) {}

  /**
   * Get product features for a specific product
   */
  @Get(':productId/features')
  async getProductFeatures(@Param('productId') productId: string) {
    try {
      const features = await this.productService.getProductFeatures(productId);
      if (!features) {
        throw new HttpException('Product not found', HttpStatus.NOT_FOUND);
      }
      return {
        success: true,
        data: features
      };
    } catch (error) {
      throw new HttpException(
        error.message || 'Failed to fetch product features',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get all product features
   */
  @Get('features/all')
  async getAllProductFeatures() {
    try {
      const features = await this.productService.getAllProductFeatures();
      return {
        success: true,
        data: features,
        count: features.length
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch product features',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get top products by criteria
   */
  @Get('ranking/top')
  async getTopProducts(
    @Query('criteria') criteria: string = 'revenue_contribution',
    @Query('limit') limit: number = 10
  ) {
    try {
      const products = await this.productService.getTopProducts(criteria, limit);
      return {
        success: true,
        data: products,
        criteria,
        count: products.length
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch top products',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get underperforming products
   */
  @Get('ranking/underperforming')
  async getUnderperformingProducts(
    @Query('criteria') criteria: string = 'sales_velocity',
    @Query('limit') limit: number = 10
  ) {
    try {
      const products = await this.productService.getUnderperformingProducts(criteria, limit);
      return {
        success: true,
        data: products,
        criteria,
        count: products.length
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch underperforming products',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get fast moving products
   */
  @Get('ranking/fast-moving')
  async getFastMovingProducts(
    @Query('velocityThreshold') velocityThreshold: number = 10.0,
    @Query('limit') limit: number = 10
  ) {
    try {
      const products = await this.productService.getFastMovingProducts(velocityThreshold, limit);
      return {
        success: true,
        data: products,
        velocityThreshold,
        count: products.length
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch fast moving products',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get slow moving products
   */
  @Get('ranking/slow-moving')
  async getSlowMovingProducts(
    @Query('velocityThreshold') velocityThreshold: number = 1.0,
    @Query('limit') limit: number = 10
  ) {
    try {
      const products = await this.productService.getSlowMovingProducts(velocityThreshold, limit);
      return {
        success: true,
        data: products,
        velocityThreshold,
        count: products.length
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch slow moving products',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get product lifecycle stage
   */
  @Get(':productId/lifecycle')
  async getProductLifecycleStage(@Param('productId') productId: string) {
    try {
      const stage = await this.productService.getProductLifecycleStage(productId);
      return {
        success: true,
        data: {
          product_id: productId,
          lifecycle_stage: stage
        }
      };
    } catch (error) {
      throw new HttpException(
        'Failed to fetch product lifecycle stage',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Get product ranking report
   */
  @Get('ranking/report')
  async getRankingReport() {
    try {
      const report = await this.productService.getRankingReport();
      return {
        success: true,
        data: report
      };
    } catch (error) {
      throw new HttpException(
        'Failed to generate ranking report',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }

  /**
   * Search products by criteria
   */
  @Get('search')
  async searchProducts(
    @Query('minRating') minRating?: number,
    @Query('maxReturnRate') maxReturnRate?: number,
    @Query('minGrowthRate') minGrowthRate?: number,
    @Query('category') category?: string
  ) {
    try {
      const products = await this.productService.searchProducts({
        minRating,
        maxReturnRate,
        minGrowthRate,
        category
      });
      return {
        success: true,
        data: products,
        count: products.length,
        filters: { minRating, maxReturnRate, minGrowthRate, category }
      };
    } catch (error) {
      throw new HttpException(
        'Failed to search products',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }
}
