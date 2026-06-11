# ML API Service Documentation

## Overview

The ML API Service is a production-ready FastAPI-based service providing endpoints for demand forecasting, customer segmentation, sentiment analysis, product recommendations, and model explainability. The service includes JWT authentication, rate limiting, comprehensive logging, health checks, and OpenAPI documentation.

## Project Structure

```
ml-engine/api/
├── main.py                          # FastAPI application entry point
├── routes/
│   ├── health.py                    # Health check endpoints
│   ├── forecast.py                  # Demand forecasting endpoints
│   ├── segment.py                   # Customer segmentation endpoints
│   ├── sentiment.py                 # Sentiment analysis endpoints
│   ├── recommendation.py            # Product recommendation endpoints
│   └── explain.py                   # Model explainability endpoints
├── middleware/
│   ├── rate_limit.py                # Rate limiting middleware
│   └── logging.py                   # Request/response logging middleware
├── security/
│   └── jwt.py                       # JWT authentication
├── services/
│   └── model_loader.py               # Model loading and caching
└── utils/
    └── logger.py                    # Logging configuration
```

## Features

### Core Features
- **FastAPI**: Modern, fast web framework for building APIs
- **Pydantic Validation**: Request/response validation with Pydantic models
- **OpenAPI Docs**: Auto-generated interactive API documentation
- **JWT Security**: Token-based authentication and authorization
- **Rate Limiting**: Configurable rate limiting per IP address
- **Logging**: Comprehensive request/response logging
- **Health Checks**: Health, readiness, and liveness endpoints
- **Model Loading**: Lazy loading and caching of ML models
- **Async Endpoints**: Asynchronous request processing
- **Error Handling**: Global exception handling with proper error responses

## Endpoints

### Health Check Endpoints

#### GET `/api/health`
Basic health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01 12:00:00",
  "uptime": 3600.5,
  "version": "1.0.0"
}
```

#### GET `/api/health/ready`
Readiness check with component status.

**Response:**
```json
{
  "status": "ready",
  "checks": {
    "database": "ready",
    "models": "ready",
    "cache": "ready"
  }
}
```

#### GET `/api/health/live`
Liveness check endpoint.

**Response:**
```json
{
  "status": "alive"
}
```

#### GET `/api/health/system`
System status with resource usage.

**Response:**
```json
{
  "status": "healthy",
  "cpu_usage": 45.2,
  "memory_usage": 62.8,
  "disk_usage": 55.1,
  "uptime": 3600.5
}
```

### Forecast Endpoints

#### POST `/api/forecast/predict`
Generate demand forecast for a product.

**Request:**
```json
{
  "product_id": "PROD_1234",
  "horizon": 30,
  "features": {
    "season": "winter",
    "promotion": true
  }
}
```

**Response:**
```json
{
  "success": true,
  "product_id": "PROD_1234",
  "forecast": [95.5, 102.3, 98.7, ...],
  "confidence_intervals": [
    {
      "lower": 75.5,
      "upper": 115.5,
      "prediction": 95.5
    }
  ],
  "metadata": {
    "horizon": 30,
    "model_version": "1.0.0",
    "generated_at": "2024-01-01T12:00:00"
  }
}
```

#### GET `/api/forecast/batch`
Generate forecasts for multiple products.

**Query Parameters:**
- `product_ids`: List of product IDs
- `horizon`: Forecast horizon in days (default: 30)

### Segment Endpoints

#### POST `/api/segment/predict`
Predict customer segment.

**Request:**
```json
{
  "customer_id": "CUST_1234",
  "features": {
    "recency": 30,
    "frequency": 10,
    "monetary": 5000
  }
}
```

**Response:**
```json
{
  "success": true,
  "customer_id": "CUST_1234",
  "segment": "High Value",
  "confidence": 0.875,
  "segment_characteristics": {
    "recency": 30,
    "frequency": 10,
    "monetary": 5000,
    "avg_order_value": 500
  },
  "metadata": {
    "model_version": "1.0.0",
    "generated_at": "2024-01-01T12:00:00"
  }
}
```

#### GET `/api/segment/batch`
Segment multiple customers.

**Query Parameters:**
- `customer_ids`: List of customer IDs

### Sentiment Endpoints

#### POST `/api/sentiment/analyze`
Analyze sentiment of text.

**Request:**
```json
{
  "text": "This product is amazing! I love it.",
  "model": "vader"
}
```

**Response:**
```json
{
  "success": true,
  "sentiment": "positive",
  "confidence": 0.925,
  "scores": {
    "positive": 0.85,
    "neutral": 0.10,
    "negative": 0.05
  },
  "metadata": {
    "model": "vader",
    "model_version": "1.0.0",
    "text_length": 38,
    "generated_at": "2024-01-01T12:00:00"
  }
}
```

#### POST `/api/sentiment/batch`
Analyze sentiment for multiple texts.

**Request Body:**
```json
{
  "texts": ["Great product!", "Not satisfied", "Average quality"],
  "model": "vader"
}
```

### Recommendation Endpoints

#### POST `/api/recommendation/predict`
Generate product recommendations for a customer.

**Request:**
```json
{
  "customer_id": "CUST_1234",
  "num_recommendations": 10,
  "context": {
    "category": "electronics",
    "price_range": "high"
  }
}
```

**Response:**
```json
{
  "success": true,
  "customer_id": "CUST_1234",
  "recommendations": [
    {
      "product_id": "PROD_5678",
      "score": 0.925,
      "reason": "similar purchases",
      "confidence": 0.875
    }
  ],
  "metadata": {
    "num_recommendations": 10,
    "model_version": "1.0.0",
    "generated_at": "2024-01-01T12:00:00"
  }
}
```

#### GET `/api/recommendation/similar/{product_id}`
Get similar products.

**Query Parameters:**
- `product_id`: Product ID
- `num_similar`: Number of similar products (default: 10)

### Explain Endpoints

#### POST `/api/explain/predict`
Generate explanation for a model prediction.

**Request:**
```json
{
  "model_type": "demand_forecast",
  "instance_id": "PROD_1234",
  "method": "shap",
  "features": {
    "feature_1": 0.5,
    "feature_2": 1.2
  }
}
```

**Response:**
```json
{
  "success": true,
  "model_type": "demand_forecast",
  "instance_id": "PROD_1234",
  "method": "shap",
  "explanation": {
    "predicted_value": 0.875,
    "confidence": 0.925,
    "top_features": [
      {
        "feature": "feature_1",
        "weight": 0.5,
        "contribution": "positive"
      }
    ],
    "base_value": 0.5
  },
  "textual_explanation": "Model Type: demand_forecast\n...",
  "metadata": {
    "model_version": "1.0.0",
    "generated_at": "2024-01-01T12:00:00"
  }
}
```

#### GET `/api/explain/history/{model_type}`
Get explanation history for a model type.

**Query Parameters:**
- `model_type`: Type of model
- `limit`: Number of recent explanations (default: 10)

## Authentication

### JWT Authentication

The API uses JWT (JSON Web Tokens) for authentication. Include the token in the Authorization header:

```
Authorization: Bearer <token>
```

### Creating Tokens

```python
from api.security.jwt import jwt_auth

token = jwt_auth.create_access_token(
    data={"sub": "user123", "role": "admin"},
    expires_delta=timedelta(minutes=30)
)
```

### Protected Endpoints

Most endpoints support optional authentication. To require authentication, use the `get_current_user` dependency:

```python
from api.security.jwt import get_current_user

@router.post("/protected")
async def protected_endpoint(user: Dict[str, Any] = Depends(get_current_user)):
    return {"user": user}
```

## Rate Limiting

The API implements rate limiting using a sliding window algorithm:

- **Default limits**: 60 requests per minute, 1000 requests per hour per IP
- **Response headers**: 
  - `X-RateLimit-Limit`: Maximum requests per minute
  - `X-RateLimit-Remaining`: Remaining requests
  - `X-RateLimit-Reset`: Unix timestamp when limit resets

### Rate Limit Response

When rate limit is exceeded:

```json
{
  "success": false,
  "error": "Rate limit exceeded",
  "detail": "Maximum 60 requests per minute allowed"
}
```

## Logging

The API logs all requests and responses with:

- Request method and path
- Client IP address
- Response status code
- Request duration
- Timestamp

Logs are stored in `ml-engine/logs/` with daily rotation.

## Model Loading

The API uses a lazy loading model loader with caching:

```python
from api.services.model_loader import model_loader

# Load model
model = model_loader.load_model("forecast_model.pkl", model_type="joblib")

# Save model
model_loader.save_model(model, "forecast_model.pkl", model_type="joblib")

# Get model info
info = model_loader.get_model_info("forecast_model.pkl")
```

## Running the Service

### Development Mode

```bash
cd ml-engine/api
python main.py
```

### Production Mode

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker

```bash
docker build -t ml-api-service .
docker run -p 8000:8000 ml-api-service
```

## Dependencies

Required Python packages:

```txt
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.5.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.6
psutil>=5.9.0
scikit-learn>=1.3.0
pandas>=2.0.0
numpy>=1.24.0
```

Install dependencies:
```bash
pip install fastapi uvicorn pydantic python-jose passlib python-multipart psutil scikit-learn pandas numpy
```

## Configuration

### Environment Variables

```bash
# JWT Configuration
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
REQUESTS_PER_MINUTE=60
REQUESTS_PER_HOUR=1000

# Logging
LOG_LEVEL=INFO
```

## API Documentation

Once the service is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Error Handling

The API uses consistent error responses:

```json
{
  "success": false,
  "error": "Error type",
  "detail": "Detailed error message"
}
```

### HTTP Status Codes

- `200 OK`: Successful request
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required or invalid
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error

## Best Practices

1. **Authentication**: Always use JWT tokens for production
2. **Rate Limiting**: Configure appropriate limits for your use case
3. **Logging**: Monitor logs for errors and performance issues
4. **Model Caching**: Use model caching to improve performance
5. **Error Handling**: Implement proper error handling in production
6. **Security**: Change SECRET_KEY in production
7. **Monitoring**: Use health checks for monitoring
8. **Documentation**: Keep API documentation up to date

## Troubleshooting

### Common Issues

**Issue**: JWT token invalid
- **Solution**: Check SECRET_KEY and token expiration

**Issue**: Rate limit exceeded
- **Solution**: Wait for rate limit to reset or increase limits

**Issue**: Model not loading
- **Solution**: Check model file path and format

**Issue**: Health check failing
- **Solution**: Check system resources and dependencies

## Performance Considerations

- **Async Processing**: Use async endpoints for I/O operations
- **Model Caching**: Cache frequently used models
- **Rate Limiting**: Protect against abuse
- **Connection Pooling**: Use connection pooling for databases
- **Monitoring**: Monitor response times and error rates

## Version History

- **v1.0.0** - Initial release with forecast, segment, sentiment, recommendation, and explain endpoints
