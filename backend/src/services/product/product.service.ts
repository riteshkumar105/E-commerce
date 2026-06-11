/**
 * Product Service
 * Service layer for product intelligence operations.
 */

import { Injectable } from '@nestjs/common';
import { ProductFeatureEngine } from '../../ml-engine/app/models/product_intelligence/product_feature_engine';
import { ProductRankingEngine } from '../../ml-engine/app/models/product_intelligence/product_ranking_engine';

export interface ProductFeatures {
  product_id: string;
  sales_velocity: number;
  return_rate: number;
  popularity_score: number;
  growth_rate: number;
  average_rating: number;
  total_revenue: number;
  revenue_contribution: number;
}

export interface ProductRanking {
  rank: number;
  product_id: string;
  score: number;
  criteria: string;
}

@Injectable()
export class ProductService {
  private featureEngine: ProductFeatureEngine;
  private rankingEngine: ProductRankingEngine;

  constructor() {
    this.featureEngine = new ProductFeatureEngine();
    this.rankingEngine = new ProductRankingEngine();
  }

  /**
   * Get product features for a specific product
   */
  async getProductFeatures(productId: string): Promise<ProductFeatures | null> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const product = features.find((p: any) => p.product_id === productId);
      return product || null;
    } catch (error) {
      console.error('Error fetching product features:', error);
      return null;
    }
  }

  /**
   * Get all product features
   */
  async getAllProductFeatures(): Promise<ProductFeatures[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      return features;
    } catch (error) {
      console.error('Error fetching all product features:', error);
      return [];
    }
  }

  /**
   * Get top products by criteria
   */
  async getTopProducts(criteria: string = 'revenue_contribution', limit: number = 10): Promise<any[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const topProducts = this.rankingEngine.rankTopProducts(features, criteria, limit);
      return topProducts;
    } catch (error) {
      console.error('Error fetching top products:', error);
      return [];
    }
  }

  /**
   * Get underperforming products
   */
  async getUnderperformingProducts(criteria: string = 'sales_velocity', limit: number = 10): Promise<any[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const underperforming = this.rankingEngine.rankUnderperformingProducts(features, criteria, limit);
      return underperforming;
    } catch (error) {
      console.error('Error fetching underperforming products:', error);
      return [];
    }
  }

  /**
   * Get fast moving products
   */
  async getFastMovingProducts(velocityThreshold: number = 10.0, limit: number = 10): Promise<any[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const fastMoving = this.rankingEngine.rankFastMovingProducts(features, velocityThreshold, 0, limit);
      return fastMoving;
    } catch (error) {
      console.error('Error fetching fast moving products:', error);
      return [];
    }
  }

  /**
   * Get slow moving products
   */
  async getSlowMovingProducts(velocityThreshold: number = 1.0, limit: number = 10): Promise<any[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const slowMoving = this.rankingEngine.rankSlowMovingProducts(features, velocityThreshold, limit);
      return slowMoving;
    } catch (error) {
      console.error('Error fetching slow moving products:', error);
      return [];
    }
  }

  /**
   * Get product lifecycle stage
   */
  async getProductLifecycleStage(productId: string): Promise<string> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const stage = this.rankingEngine.getProductLifecycleStage(features, productId);
      return stage;
    } catch (error) {
      console.error('Error fetching product lifecycle stage:', error);
      return 'unknown';
    }
  }

  /**
   * Get product ranking report
   */
  async getRankingReport(): Promise<any> {
    try {
      const features = await this.featureEngine.loadFeatures();
      const report = this.rankingEngine.generateRankingReport(features);
      return report;
    } catch (error) {
      console.error('Error generating ranking report:', error);
      return null;
    }
  }

  /**
   * Search products by criteria
   */
  async searchProducts(filters: {
    minRating?: number;
    maxReturnRate?: number;
    minGrowthRate?: number;
    category?: string;
  }): Promise<ProductFeatures[]> {
    try {
      const features = await this.featureEngine.loadFeatures();
      let filtered = features;

      if (filters.minRating) {
        filtered = filtered.filter((p: any) => p.average_rating >= filters.minRating);
      }
      if (filters.maxReturnRate) {
        filtered = filtered.filter((p: any) => p.return_rate <= filters.maxReturnRate);
      }
      if (filters.minGrowthRate) {
        filtered = filtered.filter((p: any) => p.growth_rate >= filters.minGrowthRate);
      }

      return filtered;
    } catch (error) {
      console.error('Error searching products:', error);
      return [];
    }
  }
}
