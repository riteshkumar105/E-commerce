/**
 * Error Handler Utility
 * Centralized error handling for ML API communication.
 */

export class MLApiError extends Error {
  public statusCode: number;
  public details?: any;

  constructor(message: string, statusCode: number = 500, details?: any) {
    super(message);
    this.name = 'MLApiError';
    this.statusCode = statusCode;
    this.details = details;
  }
}

export class ValidationError extends MLApiError {
  constructor(message: string, details?: any) {
    super(message, 400, details);
    this.name = 'ValidationError';
  }
}

export class AuthenticationError extends MLApiError {
  constructor(message: string = 'Authentication failed', details?: any) {
    super(message, 401, details);
    this.name = 'AuthenticationError';
  }
}

export class RateLimitError extends MLApiError {
  constructor(message: string = 'Rate limit exceeded', details?: any) {
    super(message, 429, details);
    this.name = 'RateLimitError';
  }
}

export class ServiceUnavailableError extends MLApiError {
  constructor(message: string = 'Service unavailable', details?: any) {
    super(message, 503, details);
    this.name = 'ServiceUnavailableError';
  }
}

export function handleApiError(error: any): MLApiError {
  if (error instanceof MLApiError) {
    return error;
  }

  if (error.response) {
    const status = error.response.status;
    const message = error.response.data?.error || error.response.data?.detail || error.message;
    const details = error.response.data;

    switch (status) {
      case 400:
        return new ValidationError(message, details);
      case 401:
        return new AuthenticationError(message, details);
      case 429:
        return new RateLimitError(message, details);
      case 500:
        return new MLApiError(message, status, details);
      case 503:
        return new ServiceUnavailableError(message, details);
      default:
        return new MLApiError(message, status, details);
    }
  }

  if (error.request) {
    return new ServiceUnavailableError('ML API service is unreachable');
  }

  return new MLApiError(error.message || 'An unexpected error occurred');
}

export function logError(error: MLApiError, context?: string): void {
  const contextStr = context ? `[${context}] ` : '';
  console.error(`${contextStr}${error.name}: ${error.message}`, error.details);
}
