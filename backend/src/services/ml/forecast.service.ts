/**
 * Forecast Service
 * Service for demand forecasting ML API communication.
 */

import mlApiClient from '../../utils/axios-client';
import cacheManager from '../../utils/cache';
import { handleApiError, logError, MLApiError } from '../../utils/error-handler';

export interface ForecastRequest {
  product_id: string;
  horizon?: number;
  features?: Record<string, number>;
}

export interface ForecastResponse {
  success: boolean;
  product_id: string;
  forecast: number[];
  confidence_intervals?: Array<{
    lower: number;
    upper: number;
    prediction: number;
  }>;
  metadata: {
    horizon: number;
    model_version: string;
    generated_at: string;
  };
}

export class ForecastService {
  private cachePrefix = 'forecast:';
  private cacheTTL = 300000; // 5 minutes

  async predict(request: ForecastRequest): Promise<ForecastResponse> {
    const cacheKey = `${this.cachePrefix}${request.product_id}:${request.horizon || 30}`;
    
    // Check cache first
    const cached = cacheManager.get<ForecastResponse>(cacheKey);
    if (cached) {
      console.log(`Forecast cache hit for product ${request.product_id}`);
      return cached;
    }

    try {
      const response = await mlApiClient.post<ForecastResponse>(
        '/api/forecast/predict',
        request
      );

      // Cache the response
      cacheManager.set(cacheKey, response.data, this.cacheTTL);

      return response.data;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'ForecastService.predict');
      throw mlError;
    }
  }

  async batchForecast(productIds: string[], horizon: number = 30): Promise<ForecastResponse[]> {
    const cacheKey = `${this.cachePrefix}batch:${productIds.join(',')}:${horizon}`;
    
    // Check cache first
    const cached = cacheManager.get<ForecastResponse[]>(cacheKey);
    if (cached) {
      console.log('Batch forecast cache hit');
      return cached;
    }

    try {
      const response = await mlApiClient.get<{ success: boolean; forecasts: ForecastResponse[] }>(
        '/api/forecast/batch',
        {
          params: { product_ids: productIds.join(','), horizon }
        }
      );

      const forecasts = response.data.forecasts;

      // Cache the response
      cacheManager.set(cacheKey, forecasts, this.cacheTTL);

      return forecasts;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'ForecastService.batchForecast');
      throw mlError;
    }
  }

  clearCache(productId?: string): void {
    if (productId) {
      cacheManager.clearPattern(`${this.cachePrefix}${productId}:*`);
    } else {
      cacheManager.clearPattern(`${this.cachePrefix}*`);
    }
  }
}

export default new ForecastService();
