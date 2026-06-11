/**
 * Unit Tests for ML Services
 * Tests for forecast, customer, marketing, and AI services.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { CacheManager } from '../../../utils/cache';
import { MLApiClient } from '../../../utils/axios-client';
import { handleApiError, ValidationError, AuthenticationError, RateLimitError } from '../../../utils/error-handler';

// Mock axios
vi.mock('axios', () => ({
  create: vi.fn(() => ({
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    defaults: {
      headers: {
        common: {}
      }
    },
    interceptors: {
      request: {
        use: vi.fn()
      },
      response: {
        use: vi.fn()
      }
    }
  }))
}));

describe('CacheManager', () => {
  let cacheManager: CacheManager;

  beforeEach(() => {
    cacheManager = new CacheManager(1000); // 1 second TTL for testing
  });

  afterEach(() => {
    cacheManager.clear();
  });

  it('should set and get values', () => {
    cacheManager.set('test-key', { data: 'test-value' });
    const result = cacheManager.get('test-key');
    expect(result).toEqual({ data: 'test-value' });
  });

  it('should return null for non-existent keys', () => {
    const result = cacheManager.get('non-existent-key');
    expect(result).toBeNull();
  });

  it('should expire entries after TTL', async () => {
    cacheManager.set('test-key', { data: 'test-value' }, 100); // 100ms TTL
    await new Promise(resolve => setTimeout(resolve, 150));
    const result = cacheManager.get('test-key');
    expect(result).toBeNull();
  });

  it('should delete keys', () => {
    cacheManager.set('test-key', { data: 'test-value' });
    cacheManager.delete('test-key');
    const result = cacheManager.get('test-key');
    expect(result).toBeNull();
  });

  it('should clear all entries', () => {
    cacheManager.set('key1', { data: 'value1' });
    cacheManager.set('key2', { data: 'value2' });
    cacheManager.clear();
    expect(cacheManager.has('key1')).toBe(false);
    expect(cacheManager.has('key2')).toBe(false);
  });

  it('should clear entries by pattern', () => {
    cacheManager.set('forecast:prod1', { data: 'value1' });
    cacheManager.set('forecast:prod2', { data: 'value2' });
    cacheManager.set('segment:cust1', { data: 'value3' });
    cacheManager.clearPattern('forecast:*');
    expect(cacheManager.has('forecast:prod1')).toBe(false);
    expect(cacheManager.has('forecast:prod2')).toBe(false);
    expect(cacheManager.has('segment:cust1')).toBe(true);
  });

  it('should return cache stats', () => {
    cacheManager.set('key1', { data: 'value1' });
    cacheManager.set('key2', { data: 'value2' });
    const stats = cacheManager.getStats();
    expect(stats.size).toBe(2);
    expect(stats.keys).toContain('key1');
    expect(stats.keys).toContain('key2');
  });
});

describe('Error Handler', () => {
  it('should handle validation errors', () => {
    const error = {
      response: {
        status: 400,
        data: { error: 'Invalid input' }
      }
    };
    const mlError = handleApiError(error);
    expect(mlError).toBeInstanceOf(ValidationError);
    expect(mlError.statusCode).toBe(400);
  });

  it('should handle authentication errors', () => {
    const error = {
      response: {
        status: 401,
        data: { error: 'Unauthorized' }
      }
    };
    const mlError = handleApiError(error);
    expect(mlError).toBeInstanceOf(AuthenticationError);
    expect(mlError.statusCode).toBe(401);
  });

  it('should handle rate limit errors', () => {
    const error = {
      response: {
        status: 429,
        data: { error: 'Rate limit exceeded' }
      }
    };
    const mlError = handleApiError(error);
    expect(mlError).toBeInstanceOf(RateLimitError);
    expect(mlError.statusCode).toBe(429);
  });

  it('should handle service unavailable errors', () => {
    const error = {
      response: {
        status: 503,
        data: { error: 'Service unavailable' }
      }
    };
    const mlError = handleApiError(error);
    expect(mlError).toBeInstanceOf(RateLimitError);
    expect(mlError.statusCode).toBe(503);
  });

  it('should handle network errors', () => {
    const error = {
      request: {}
    };
    const mlError = handleApiError(error);
    expect(mlError.statusCode).toBe(503);
    expect(mlError.message).toContain('unreachable');
  });

  it('should handle unknown errors', () => {
    const error = new Error('Unknown error');
    const mlError = handleApiError(error);
    expect(mlError.statusCode).toBe(500);
  });
});

describe('MLApiClient', () => {
  it('should create client with base URL', () => {
    const client = new MLApiClient('http://localhost:8000');
    expect(client).toBeDefined();
  });

  it('should set auth token', () => {
    const client = new MLApiClient('http://localhost:8000');
    client.setAuthToken('test-token');
    expect(client['client'].defaults.headers.common['Authorization']).toBe('Bearer test-token');
  });

  it('should remove auth token', () => {
    const client = new MLApiClient('http://localhost:8000');
    client.setAuthToken('test-token');
    client.removeAuthToken();
    expect(client['client'].defaults.headers.common['Authorization']).toBeUndefined();
  });
});
