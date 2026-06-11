# Backend Integration Documentation

## Overview

The Backend Integration layer connects the Node.js backend with the FastAPI ML Engine, providing a centralized communication layer with retry logic, caching, error handling, and validation.

## Project Structure

```
backend/src/
├── services/ml/
│   ├── forecast.service.ts              # Demand forecasting service
│   ├── customer.service.ts              # Customer segmentation service
│   ├── marketing.service.ts             # Marketing service (sentiment, recommendations)
│   ├── ai.service.ts                   # AI explainability service
│   └── __tests__/
│       └── services.test.ts             # Unit tests for services
└── utils/
    ├── axios-client.ts                 # Axios client with retry logic
    ├── cache.ts                        # In-memory caching mechanism
    └── error-handler.ts                # Centralized error handling
```

## Components

### 1. Axios Client (`axios-client.ts`)

Centralized HTTP client with retry logic for ML API communication.

**Features:**
- Automatic retry with exponential backoff
- Request/response logging
- JWT authentication support
- Configurable retry conditions
- Request duration tracking

**Configuration:**
```typescript
const retryConfig = {
  maxRetries: 3,
  retryDelay: 1000,
  retryCondition: (error) => {
    return !error.response || (error.response.status >= 500 && error.response.status < 600);
  }
};
```

**Usage:**
```typescript
import mlApiClient from './utils/axios-client';

// GET request
const response = await mlApiClient.get('/api/endpoint');

// POST request
const response = await mlApiClient.post('/api/endpoint', data);

// Set auth token
mlApiClient.setAuthToken('your-jwt-token');

// Remove auth token
mlApiClient.removeAuthToken();
```

### 2. Cache Manager (`cache.ts`)

In-memory caching mechanism for ML API responses.

**Features:**
- TTL (Time To Live) support
- Automatic expiration cleanup
- Pattern-based cache clearing
- Cache statistics
- Thread-safe operations

**Usage:**
```typescript
import cacheManager from './utils/cache';

// Set value with default TTL
cacheManager.set('key', data);

// Set value with custom TTL (5 minutes)
cacheManager.set('key', data, 300000);

// Get value
const data = cacheManager.get('key');

// Check if key exists
const exists = cacheManager.has('key');

// Delete specific key
cacheManager.delete('key');

// Clear all entries
cacheManager.clear();

// Clear entries by pattern
cacheManager.clearPattern('forecast:*');

// Get cache statistics
const stats = cacheManager.getStats();
```

### 3. Error Handler (`error-handler.ts`)

Centralized error handling for ML API communication.

**Features:**
- Custom error classes (ValidationError, AuthenticationError, RateLimitError, ServiceUnavailableError)
- Automatic error classification
- Detailed error logging
- Consistent error responses

**Error Classes:**
- `MLApiError` - Base error class
- `ValidationError` - 400 errors
- `AuthenticationError` - 401 errors
- `RateLimitError` - 429 errors
- `ServiceUnavailableError` - 503 errors

**Usage:**
```typescript
import { handleApiError, logError, ValidationError, AuthenticationError } from './utils/error-handler';

try {
  const response = await mlApiClient.post('/api/endpoint', data);
} catch (error) {
  const mlError = handleApiError(error);
  logError(mlError, 'ServiceName.method');
  throw mlError;
}
```

### 4. Forecast Service (`forecast.service.ts`)

Service for demand forecasting ML API communication.

**Features:**
- Single product forecasting
- Batch forecasting
- Automatic caching (5 minutes TTL)
- Cache invalidation support

**Methods:**
```typescript
import forecastService from './services/ml/forecast.service';

// Single forecast
const forecast = await forecastService.predict({
  product_id: 'PROD_1234',
  horizon: 30,
  features: { season: 'winter' }
});

// Batch forecast
const forecasts = await forecastService.batchForecast(['PROD_1', 'PROD_2'], 30);

// Clear cache
forecastService.clearCache('PROD_1234'); // Clear specific product
forecastService.clearCache(); // Clear all forecasts
```

### 5. Customer Service (`customer.service.ts`)

Service for customer segmentation ML API communication.

**Features:**
- Single customer segmentation
- Batch segmentation
- Automatic caching (10 minutes TTL)
- Cache invalidation support

**Methods:**
```typescript
import customerService from './services/ml/customer.service';

// Single segment
const segment = await customerService.predictSegment({
  customer_id: 'CUST_1234',
  features: { recency: 30, frequency: 10, monetary: 5000 }
});

// Batch segment
const segments = await customerService.batchSegment(['CUST_1', 'CUST_2']);

// Clear cache
customerService.clearCache('CUST_1234'); // Clear specific customer
customerService.clearCache(); // Clear all segments
```

### 6. Marketing Service (`marketing.service.ts`)

Service for marketing-related ML API communication (sentiment analysis, recommendations).

**Features:**
- Sentiment analysis (single and batch)
- Product recommendations
- Similar products
- Automatic caching (5 minutes TTL)
- Cache invalidation support

**Methods:**
```typescript
import marketingService from './services/ml/marketing.service';

// Analyze sentiment
const sentiment = await marketingService.analyzeSentiment({
  text: 'This product is amazing!',
  model: 'vader'
});

// Batch sentiment
const sentiments = await marketingService.batchSentiment(['Great!', 'Not satisfied']);

// Get recommendations
const recommendations = await marketingService.getRecommendations({
  customer_id: 'CUST_1234',
  num_recommendations: 10,
  context: { category: 'electronics' }
});

// Get similar products
const similar = await marketingService.getSimilarProducts('PROD_1234', 10);

// Clear cache
marketingService.clearSentimentCache();
marketingService.clearRecommendationCache('CUST_1234');
```

### 7. AI Service (`ai.service.ts`)

Service for AI explainability ML API communication.

**Features:**
- Model explanation generation
- Explanation history retrieval
- Automatic caching (10 minutes TTL)
- Cache invalidation support

**Methods:**
```typescript
import aiService from './services/ml/ai.service';

// Explain prediction
const explanation = await aiService.explainPrediction({
  model_type: 'demand_forecast',
  instance_id: 'PROD_1234',
  method: 'shap',
  features: { feature_1: 0.5, feature_2: 1.2 }
});

// Get explanation history
const history = await aiService.getExplanationHistory('demand_forecast', 10);

// Clear cache
aiService.clearCache('demand_forecast', 'PROD_1234'); // Clear specific
aiService.clearCache('demand_forecast'); // Clear by model type
aiService.clearCache(); // Clear all explanations
```

## Configuration

### Environment Variables

```bash
# ML API Configuration
ML_API_URL=http://localhost:8000

# Cache Configuration
CACHE_TTL_DEFAULT=300000
CACHE_CLEANUP_INTERVAL=60000

# Retry Configuration
MAX_RETRIES=3
RETRY_DELAY=1000
```

### Service Configuration

Each service can be configured with custom cache TTL:

```typescript
// In service constructor
private cacheTTL = 300000; // 5 minutes
```

## Integration Example

### Example Controller

```typescript
import { Controller, Get, Post, Body, Param } from '@nestjs/common';
import forecastService from '../services/ml/forecast.service';
import customerService from '../services/ml/customer.service';
import marketingService from '../services/ml/marketing.service';
import aiService from '../services/ml/ai.service';

@Controller('ml')
export class MLController {
  @Post('forecast')
  async forecast(@Body() body: any) {
    return await forecastService.predict(body);
  }

  @Post('segment')
  async segment(@Body() body: any) {
    return await customerService.predictSegment(body);
  }

  @Post('sentiment')
  async sentiment(@Body() body: any) {
    return await marketingService.analyzeSentiment(body);
  }

  @Post('recommendations')
  async recommendations(@Body() body: any) {
    return await marketingService.getRecommendations(body);
  }

  @Post('explain')
  async explain(@Body() body: any) {
    return await aiService.explainPrediction(body);
  }
}
```

## Error Handling

All services use centralized error handling. Errors are automatically classified and logged:

```typescript
try {
  const forecast = await forecastService.predict(request);
  return forecast;
} catch (error) {
  if (error instanceof ValidationError) {
    // Handle validation errors
  } else if (error instanceof AuthenticationError) {
    // Handle authentication errors
  } else if (error instanceof RateLimitError) {
    // Handle rate limit errors
  } else {
    // Handle other errors
  }
}
```

## Caching Strategy

### Cache Keys

Services use consistent cache key patterns:
- Forecast: `forecast:{product_id}:{horizon}`
- Segment: `segment:{customer_id}`
- Sentiment: `sentiment:{text_hash}`
- Recommendation: `recommendation:{customer_id}:{num}`
- Explain: `explain:{model_type}:{instance_id}:{method}`

### Cache TTL

- Forecast: 5 minutes
- Segment: 10 minutes
- Sentiment: 5 minutes
- Recommendation: 5 minutes
- Explain: 10 minutes

### Cache Invalidation

Services provide methods to clear cache:
- Clear specific entry
- Clear by pattern
- Clear all entries

## Testing

### Running Tests

```bash
# Run all tests
npm test

# Run specific test file
npm test services.test.ts

# Run with coverage
npm test -- --coverage
```

### Test Coverage

Tests cover:
- Cache manager operations
- Error handling
- Axios client configuration
- Service methods (mocked)

## Performance Considerations

1. **Caching**: Use appropriate cache TTL for your use case
2. **Retry Logic**: Configure retry limits to avoid excessive retries
3. **Batch Operations**: Use batch methods when possible
4. **Cache Invalidation**: Clear cache when data changes
5. **Error Handling**: Implement proper error handling in controllers

## Troubleshooting

### Common Issues

**Issue**: Cache not working
- **Solution**: Check cache TTL and ensure cache manager is initialized

**Issue**: Retries not working
- **Solution**: Check retry configuration and error conditions

**Issue**: Authentication errors
- **Solution**: Ensure JWT token is set with `mlApiClient.setAuthToken()`

**Issue**: Rate limit errors
- **Solution**: Implement backoff strategy and reduce request frequency

## Dependencies

Required packages:

```json
{
  "axios": "^1.6.0",
  "vitest": "^1.0.0"
}
```

Install dependencies:
```bash
npm install axios vitest
```

## Best Practices

1. **Use Services**: Always use service classes instead of direct API calls
2. **Handle Errors**: Implement proper error handling in controllers
3. **Cache Appropriately**: Use caching for frequently accessed data
4. **Clear Cache**: Clear cache when underlying data changes
5. **Monitor Logs**: Monitor logs for errors and performance issues
6. **Configure Retries**: Configure retry limits based on your SLA
7. **Use Batch Operations**: Use batch methods for multiple requests
8. **Validate Input**: Validate input before sending to ML API

## Version History

- **v1.0.0** - Initial release with forecast, customer, marketing, and AI services
