/**
 * Axios Client with Retry Logic
 * Centralized HTTP client with retry mechanism for ML API communication.
 */

import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse, AxiosError } from 'axios';

export interface RetryConfig {
  maxRetries: number;
  retryDelay: number;
  retryCondition?: (error: AxiosError) => boolean;
}

export const defaultRetryConfig: RetryConfig = {
  maxRetries: 3,
  retryDelay: 1000,
  retryCondition: (error: AxiosError) => {
    // Retry on network errors and 5xx errors
    return !error.response || (error.response.status >= 500 && error.response.status < 600);
  }
};

class MLApiClient {
  private client: AxiosInstance;
  private retryConfig: RetryConfig;

  constructor(baseURL: string, retryConfig: Partial<RetryConfig> = {}) {
    this.retryConfig = { ...defaultRetryConfig, ...retryConfig };
    
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors(): void {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        // Add timestamp to track request duration
        config.metadata = { startTime: Date.now() };
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor with retry logic
    this.client.interceptors.response.use(
      (response) => {
        // Log request duration
        const duration = Date.now() - (response.config.metadata?.startTime || Date.now());
        console.log(`Request to ${response.config.url} completed in ${duration}ms`);
        return response;
      },
      async (error: AxiosError) => {
        const config = error.config as any;
        
        // If no config or retries exhausted, reject
        if (!config || config.__retryCount >= this.retryConfig.maxRetries) {
          return Promise.reject(error);
        }

        // Check if error is retryable
        if (this.retryConfig.retryCondition && !this.retryConfig.retryCondition(error)) {
          return Promise.reject(error);
        }

        // Increment retry count
        config.__retryCount = config.__retryCount || 0;
        config.__retryCount += 1;

        // Calculate delay with exponential backoff
        const delay = this.retryConfig.retryDelay * Math.pow(2, config.__retryCount - 1);
        
        console.log(`Retrying request to ${config.url} (attempt ${config.__retryCount}/${this.retryConfig.maxRetries}) after ${delay}ms`);

        // Wait before retrying
        await new Promise(resolve => setTimeout(resolve, delay));

        // Retry the request
        return this.client(config);
      }
    );
  }

  public async get<T>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.get<T>(url, config);
  }

  public async post<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.post<T>(url, data, config);
  }

  public async put<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.put<T>(url, data, config);
  }

  public async delete<T>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> {
    return this.client.delete<T>(url, config);
  }

  public setAuthToken(token: string): void {
    this.client.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  }

  public removeAuthToken(): void {
    delete this.client.defaults.headers.common['Authorization'];
  }
}

// Create ML API client instance
const mlApiUrl = process.env.ML_API_URL || 'http://localhost:8000';
export const mlApiClient = new MLApiClient(mlApiUrl);
export { MLApiClient };

export default mlApiClient;
