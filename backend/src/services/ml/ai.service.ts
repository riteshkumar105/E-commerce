/**
 * AI Service
 * Service for AI explainability ML API communication.
 */

import mlApiClient from '../../utils/axios-client';
import cacheManager from '../../utils/cache';
import { handleApiError, logError, MLApiError } from '../../utils/error-handler';

export interface ExplainRequest {
  model_type: string;
  instance_id: string;
  method?: string;
  features?: Record<string, number>;
}

export interface ExplainResponse {
  success: boolean;
  model_type: string;
  instance_id: string;
  method: string;
  explanation: {
    predicted_value: number;
    confidence: number;
    top_features: Array<{
      feature: string;
      weight: number;
      contribution: string;
    }>;
    base_value: number;
  };
  textual_explanation: string;
  metadata: {
    model_version: string;
    generated_at: string;
  };
}

export class AIService {
  private cachePrefix = 'explain:';
  private cacheTTL = 600000; // 10 minutes

  async explainPrediction(request: ExplainRequest): Promise<ExplainResponse> {
    const cacheKey = `${this.cachePrefix}${request.model_type}:${request.instance_id}:${request.method || 'shap'}`;
    
    // Check cache first
    const cached = cacheManager.get<ExplainResponse>(cacheKey);
    if (cached) {
      console.log(`Explanation cache hit for ${request.model_type}:${request.instance_id}`);
      return cached;
    }

    try {
      const response = await mlApiClient.post<ExplainResponse>(
        '/api/explain/predict',
        request
      );

      // Cache the response
      cacheManager.set(cacheKey, response.data, this.cacheTTL);

      return response.data;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'AIService.explainPrediction');
      throw mlError;
    }
  }

  async getExplanationHistory(modelType: string, limit: number = 10): Promise<Array<{
    instance_id: string;
    timestamp: string;
    method: string;
    confidence: number;
  }>> {
    const cacheKey = `${this.cachePrefix}history:${modelType}:${limit}`;
    
    // Check cache first
    const cached = cacheManager.get<Array<{
      instance_id: string;
      timestamp: string;
      method: string;
      confidence: number;
    }>>(cacheKey);
    if (cached) {
      console.log(`Explanation history cache hit for ${modelType}`);
      return cached;
    }

    try {
      const response = await mlApiClient.get<{ success: boolean; history: any[] }>(
        `/api/explain/history/${modelType}`,
        {
          params: { limit }
        }
      );

      const history = response.data.history;

      // Cache the response
      cacheManager.set(cacheKey, history, this.cacheTTL);

      return history as Array<{
        instance_id: string;
        timestamp: string;
        method: string;
        confidence: number;
      }>;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'AIService.getExplanationHistory');
      throw mlError;
    }
  }

  clearCache(modelType?: string, instanceId?: string): void {
    if (modelType && instanceId) {
      cacheManager.clearPattern(`${this.cachePrefix}${modelType}:${instanceId}:*`);
    } else if (modelType) {
      cacheManager.clearPattern(`${this.cachePrefix}${modelType}:*`);
    } else {
      cacheManager.clearPattern(`${this.cachePrefix}*`);
    }
  }
}

export default new AIService();
