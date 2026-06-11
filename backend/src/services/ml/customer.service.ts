/**
 * Customer Service
 * Service for customer segmentation ML API communication.
 */

import mlApiClient from '../../utils/axios-client';
import cacheManager from '../../utils/cache';
import { handleApiError, logError, MLApiError } from '../../utils/error-handler';

export interface SegmentRequest {
  customer_id: string;
  features?: Record<string, number>;
}

export interface SegmentResponse {
  success: boolean;
  customer_id: string;
  segment: string;
  confidence: number;
  segment_characteristics: {
    recency: number;
    frequency: number;
    monetary: number;
    avg_order_value: number;
  };
  metadata: {
    model_version: string;
    generated_at: string;
  };
}

export class CustomerService {
  private cachePrefix = 'segment:';
  private cacheTTL = 600000; // 10 minutes

  async predictSegment(request: SegmentRequest): Promise<SegmentResponse> {
    const cacheKey = `${this.cachePrefix}${request.customer_id}`;
    
    // Check cache first
    const cached = cacheManager.get<SegmentResponse>(cacheKey);
    if (cached) {
      console.log(`Segment cache hit for customer ${request.customer_id}`);
      return cached;
    }

    try {
      const response = await mlApiClient.post<SegmentResponse>(
        '/api/segment/predict',
        request
      );

      // Cache the response
      cacheManager.set(cacheKey, response.data, this.cacheTTL);

      return response.data;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'CustomerService.predictSegment');
      throw mlError;
    }
  }

  async batchSegment(customerIds: string[]): Promise<SegmentResponse[]> {
    const cacheKey = `${this.cachePrefix}batch:${customerIds.join(',')}`;
    
    // Check cache first
    const cached = cacheManager.get<SegmentResponse[]>(cacheKey);
    if (cached) {
      console.log('Batch segment cache hit');
      return cached;
    }

    try {
      const response = await mlApiClient.get<{ success: boolean; segments: SegmentResponse[] }>(
        '/api/segment/batch',
        {
          params: { customer_ids: customerIds.join(',') }
        }
      );

      const segments = response.data.segments;

      // Cache the response
      cacheManager.set(cacheKey, segments, this.cacheTTL);

      return segments;
    } catch (error) {
      const mlError = handleApiError(error);
      logError(mlError, 'CustomerService.batchSegment');
      throw mlError;
    }
  }

  clearCache(customerId?: string): void {
    if (customerId) {
      cacheManager.delete(`${this.cachePrefix}${customerId}`);
    } else {
      cacheManager.clearPattern(`${this.cachePrefix}*`);
    }
  }
}

export default new CustomerService();
