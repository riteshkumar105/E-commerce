/**
 * Marketing Service
 * Service for marketing-related ML API communication (sentiment analysis, recommendations).
 */

import mlApiClient from '../../utils/axios-client';
import cacheManager from '../../utils/cache';
import { handleApiError, logError, MLApiError } from '../../utils/error-handler';

export interface SentimentRequest {
  text: string;
  model?: string;
}

export interface SentimentResponse {
  success: boolean;
  sentiment: string;
  confidence: number;
  scores: {
    positive: number;
    neutral: number;
    negative: number;
  };
  metadata: {
    model: string;
    model_version: string;
    text_length: number;
    generated_at: string;
  };
}

export interface RecommendationRequest {
  customer_id: string;
  num_recommendations?: number;
  context?: Record<string, any>;
}

export interface RecommendationResponse {
  success: boolean;
  customer_id: string;
  recommendations: Array<{
    product_id: string;
    score: number;
    reason: string;
    confidence: number;
  }>;
  metadata: {
    num_recommendations: number;
    model_version: string;
    generated_at: string;
  };
}

export class MarketingService {
  private sentimentCachePrefix = 'sentiment:';
  private recommendationCachePrefix = 'recommendation:';
  private cacheTTL = 300000; // 5 minutes

  async analyzeSentiment(request: SentimentRequest): Promise<SentimentResponse> {
    const cacheKey = `${this.sentimentCachePrefix}${request.text.substring(0, 50)}`;
    
    // Check cache first
    const cached = cacheManager.get<SentimentResponse>(cacheKey);
    if (cached) {
      console.log('Sentiment cache hit');
      return cached;
    }

    try {
      const response = await mlApiClient.post<SentimentResponse>(
        '/api/sentiment/analyze',
        request
      );

      // Cache the response
      cacheManager.set(cacheKey, response.data, this.cacheTTL);

      return response.data;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'MarketingService.analyzeSentiment');
      throw mlError;
    }
  }

  async batchSentiment(texts: string[], model: string = 'vader'): Promise<SentimentResponse[]> {
    const cacheKey = `${this.sentimentCachePrefix}batch:${texts.length}:${model}`;
    
    // Check cache first
    const cached = cacheManager.get<SentimentResponse[]>(cacheKey);
    if (cached) {
      console.log('Batch sentiment cache hit');
      return cached;
    }

    try {
      const response = await mlApiClient.post<{ success: boolean; sentiments: SentimentResponse[] }>(
        '/api/sentiment/batch',
        { texts, model }
      );

      const sentiments = response.data.sentiments;

      // Cache the response
      cacheManager.set(cacheKey, sentiments, this.cacheTTL);

      return sentiments;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'MarketingService.batchSentiment');
      throw mlError;
    }
  }

  async getRecommendations(request: RecommendationRequest): Promise<RecommendationResponse> {
    const cacheKey = `${this.recommendationCachePrefix}${request.customer_id}:${request.num_recommendations || 10}`;
    
    // Check cache first
    const cached = cacheManager.get<RecommendationResponse>(cacheKey);
    if (cached) {
      console.log(`Recommendation cache hit for customer ${request.customer_id}`);
      return cached;
    }

    try {
      const response = await mlApiClient.post<RecommendationResponse>(
        '/api/recommendation/predict',
        request
      );

      // Cache the response
      cacheManager.set(cacheKey, response.data, this.cacheTTL);

      return response.data;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'MarketingService.getRecommendations');
      throw mlError;
    }
  }

  async getSimilarProducts(productId: string, numSimilar: number = 10): Promise<Array<{
    product_id: string;
    similarity_score: number;
    reason: string;
  }>> {
    const cacheKey = `${this.recommendationCachePrefix}similar:${productId}:${numSimilar}`;
    
    // Check cache first
    const cached = cacheManager.get<Array<{
      product_id: string;
      similarity_score: number;
      reason: string;
    }>>(cacheKey);
    if (cached) {
      console.log(`Similar products cache hit for ${productId}`);
      return cached;
    }

    try {
      const response = await mlApiClient.get<{ success: boolean; similar_products: any[] }>(
        `/api/recommendation/similar/${productId}`,
        {
          params: { num_similar: numSimilar }
        }
      );

      const similarProducts = response.data.similar_products;

      // Cache the response
      cacheManager.set(cacheKey, similarProducts, this.cacheTTL);

      return similarProducts as Array<{
        product_id: string;
        similarity_score: number;
        reason: string;
      }>;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'MarketingService.getSimilarProducts');
      throw mlError;
    }
  }

  clearSentimentCache(): void {
    cacheManager.clearPattern(`${this.sentimentCachePrefix}*`);
  }

  clearRecommendationCache(customerId?: string): void {
    if (customerId) {
      cacheManager.clearPattern(`${this.recommendationCachePrefix}${customerId}:*`);
    } else {
      cacheManager.clearPattern(`${this.recommendationCachePrefix}*`);
    }
  }
}

export default new MarketingService();
