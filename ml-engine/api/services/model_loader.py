"""
Model Loader Service
Lazy loading and caching of ML models.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import logging
import pickle
import joblib
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)


class ModelLoader:
    """
    Model loader with lazy loading and caching.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize model loader.
        
        Args:
            base_path: Base directory for models
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self._cache: Dict[str, Any] = {}
        
        logger.info("ModelLoader initialized")
    
    def load_model(
        self,
        model_name: str,
        model_type: str = 'sklearn'
    ) -> Any:
        """
        Load model with caching.
        
        Args:
            model_name: Name of the model file
            model_type: Type of model ('sklearn', 'pickle', 'joblib')
            
        Returns:
            Loaded model
        """
        # Check cache
        cache_key = f"{model_name}_{model_type}"
        if cache_key in self._cache:
            logger.info(f"Model loaded from cache: {model_name}")
            return self._cache[cache_key]
        
        # Load model
        model_path = self.models_path / model_name
        
        if not model_path.exists():
            logger.warning(f"Model file not found: {model_path}")
            return None
        
        try:
            if model_type == 'pickle':
                with open(model_path, 'rb') as f:
                    model = pickle.load(f)
            elif model_type == 'joblib':
                model = joblib.load(model_path)
            else:
                raise ValueError(f"Unknown model type: {model_type}")
            
            # Cache model
            self._cache[cache_key] = model
            logger.info(f"Model loaded: {model_name}")
            
            return model
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {e}")
            raise
    
    def save_model(
        self,
        model: Any,
        model_name: str,
        model_type: str = 'joblib'
    ):
        """
        Save model to disk.
        
        Args:
            model: Model to save
            model_name: Name for the model file
            model_type: Type of model ('sklearn', 'pickle', 'joblib')
        """
        model_path = self.models_path / model_name
        
        try:
            if model_type == 'pickle':
                with open(model_path, 'wb') as f:
                    pickle.dump(model, f)
            elif model_type == 'joblib':
                joblib.dump(model, model_path)
            else:
                raise ValueError(f"Unknown model type: {model_type}")
            
            # Update cache
            cache_key = f"{model_name}_{model_type}"
            self._cache[cache_key] = model
            
            logger.info(f"Model saved: {model_name}")
        except Exception as e:
            logger.error(f"Error saving model {model_name}: {e}")
            raise
    
    def clear_cache(self):
        """Clear model cache."""
        self._cache.clear()
        logger.info("Model cache cleared")
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a model.
        
        Args:
            model_name: Name of the model
            
        Returns:
            Model information dictionary
        """
        model_path = self.models_path / model_name
        
        if not model_path.exists():
            return None
        
        return {
            'name': model_name,
            'path': str(model_path),
            'size': model_path.stat().st_size,
            'cached': f"{model_name}_sklearn" in self._cache
        }


# Global model loader instance
model_loader = ModelLoader()
