"""
Unit Tests for ML API Service
Comprehensive unit tests for API endpoints and components.
"""

import unittest
import sys
from pathlib import Path
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from main import app

client = TestClient(app)


class TestHealthEndpoints(unittest.TestCase):
    """Unit tests for health check endpoints."""
    
    def test_health_check(self):
        """Test basic health check endpoint."""
        response = client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "healthy")
    
    def test_readiness_check(self):
        """Test readiness check endpoint."""
        response = client.get("/api/health/ready")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("checks", data)
    
    def test_liveness_check(self):
        """Test liveness check endpoint."""
        response = client.get("/api/health/live")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "alive")
    
    def test_system_status(self):
        """Test system status endpoint."""
        response = client.get("/api/health/system")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("cpu_usage", data)
        self.assertIn("memory_usage", data)


class TestForecastEndpoints(unittest.TestCase):
    """Unit tests for forecast endpoints."""
    
    def test_predict_forecast(self):
        """Test forecast prediction endpoint."""
        request_data = {
            "product_id": "PROD_1234",
            "horizon": 30
        }
        response = client.post("/api/forecast/predict", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["product_id"], "PROD_1234")
        self.assertIn("forecast", data)
    
    def test_batch_forecast(self):
        """Test batch forecast endpoint."""
        response = client.get("/api/forecast/batch?product_ids=PROD_1,PROD_2&horizon=30")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("forecasts", data)


class TestSegmentEndpoints(unittest.TestCase):
    """Unit tests for segment endpoints."""
    
    def test_predict_segment(self):
        """Test segment prediction endpoint."""
        request_data = {
            "customer_id": "CUST_1234"
        }
        response = client.post("/api/segment/predict", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["customer_id"], "CUST_1234")
        self.assertIn("segment", data)
    
    def test_batch_segment(self):
        """Test batch segment endpoint."""
        response = client.get("/api/segment/batch?customer_ids=CUST_1,CUST_2")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("segments", data)


class TestSentimentEndpoints(unittest.TestCase):
    """Unit tests for sentiment endpoints."""
    
    def test_analyze_sentiment(self):
        """Test sentiment analysis endpoint."""
        request_data = {
            "text": "This product is amazing!",
            "model": "vader"
        }
        response = client.post("/api/sentiment/analyze", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("sentiment", data)
        self.assertIn("confidence", data)
    
    def test_batch_sentiment(self):
        """Test batch sentiment endpoint."""
        request_data = {
            "texts": ["Great product!", "Not satisfied"],
            "model": "vader"
        }
        response = client.post("/api/sentiment/batch", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("sentiments", data)


class TestRecommendationEndpoints(unittest.TestCase):
    """Unit tests for recommendation endpoints."""
    
    def test_predict_recommendations(self):
        """Test recommendation prediction endpoint."""
        request_data = {
            "customer_id": "CUST_1234",
            "num_recommendations": 10
        }
        response = client.post("/api/recommendation/predict", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["customer_id"], "CUST_1234")
        self.assertIn("recommendations", data)
    
    def test_similar_products(self):
        """Test similar products endpoint."""
        response = client.get("/api/recommendation/similar/PROD_1234?num_similar=10")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("similar_products", data)


class TestExplainEndpoints(unittest.TestCase):
    """Unit tests for explain endpoints."""
    
    def test_explain_prediction(self):
        """Test explain prediction endpoint."""
        request_data = {
            "model_type": "demand_forecast",
            "instance_id": "PROD_1234",
            "method": "shap"
        }
        response = client.post("/api/explain/predict", json=request_data)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["model_type"], "demand_forecast")
        self.assertIn("explanation", data)
        self.assertIn("textual_explanation", data)
    
    def test_explanation_history(self):
        """Test explanation history endpoint."""
        response = client.get("/api/explain/history/demand_forecast?limit=10")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("history", data)


class TestRootEndpoint(unittest.TestCase):
    """Unit tests for root endpoint."""
    
    def test_root(self):
        """Test root endpoint."""
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("service", data)
        self.assertIn("version", data)
        self.assertIn("status", data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
