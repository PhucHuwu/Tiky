"""
Model Manager Service
Handles model lifecycle: training, loading, evaluation, and status tracking
"""
import sys
from pathlib import Path
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
import threading
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import MODEL_SAVE_DIR, settings
from database.connection import get_db, MODELS_COLLECTION, TRAINING_HISTORY_COLLECTION, BOOKS_COLLECTION
from database.models import ModelInfo, ModelStatus, ModelMetrics, TrainingHistory
from models.collaborative_filtering import UserBasedCF, ItemBasedCF
from models.content_based import ContentBasedFiltering
from models.hybrid_model import HybridModel
from evaluation.metrics import full_evaluation
from evaluation.train_test_split import stratified_user_split
from data.data_cleaning import get_clean_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Model registry
MODEL_REGISTRY = {
    'user_based_cf': {
        'class': UserBasedCF,
        'display_name': 'User-Based Collaborative Filtering',
        'requires_books': False
    },
    'item_based_cf': {
        'class': ItemBasedCF,
        'display_name': 'Item-Based Collaborative Filtering',
        'requires_books': False
    },
    'content_based': {
        'class': ContentBasedFiltering,
        'display_name': 'Content-Based Filtering',
        'requires_books': True
    },
    'hybrid': {
        'class': HybridModel,
        'display_name': 'Hybrid Model',
        'requires_books': True
    }
}


class ModelManager:
    """Manages recommendation models lifecycle"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.models: Dict[str, Any] = {}
        self.training_status: Dict[str, ModelStatus] = {}
        self.training_tasks: Dict[str, asyncio.Task] = {}
        self.training_logs: Dict[str, List[Dict[str, Any]]] = {}  # Store logs per model
        self._initialized = True
        
        # Try to load existing models
        self._load_saved_models()
    
    def add_log(self, model_name: str, message: str, level: str = "info"):
        """Add a log entry for a model's training process"""
        if model_name not in self.training_logs:
            self.training_logs[model_name] = []
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "level": level
        }
        self.training_logs[model_name].append(log_entry)
        logger.info(f"[{model_name}] {message}")
    
    def get_training_logs(self, model_name: str) -> List[Dict[str, Any]]:
        """Get training logs for a specific model"""
        return self.training_logs.get(model_name, [])
    
    def clear_logs(self, model_name: str):
        """Clear logs for a model"""
        self.training_logs[model_name] = []
    
    def _load_saved_models(self):
        """Load previously saved models from disk"""
        for model_name, config in MODEL_REGISTRY.items():
            try:
                filepath = MODEL_SAVE_DIR / f"{model_name}.pkl"
                if filepath.exists():
                    model_class = config['class']
                    self.models[model_name] = model_class.load(str(filepath))
                    self.training_status[model_name] = ModelStatus.TRAINED
                    logger.info(f"Loaded saved model: {model_name}")
            except Exception as e:
                logger.warning(f"Could not load model {model_name}: {e}")
                self.training_status[model_name] = ModelStatus.NOT_TRAINED
    
    def get_model(self, model_name: str) -> Optional[Any]:
        """Get a loaded model by name"""
        return self.models.get(model_name)
    
    def get_model_status(self, model_name: str) -> ModelStatus:
        """Get the current status of a model"""
        return self.training_status.get(model_name, ModelStatus.NOT_TRAINED)
    
    def get_all_models_info(self) -> List[Dict[str, Any]]:
        """Get information about all models"""
        db = get_db()
        models_col = db[MODELS_COLLECTION]
        
        result = []
        for model_name, config in MODEL_REGISTRY.items():
            # Try to get from database
            stored = models_col.find_one({'name': model_name})
            
            info = {
                'name': model_name,
                'display_name': config['display_name'],
                'status': self.training_status.get(model_name, ModelStatus.NOT_TRAINED).value,
                'is_loaded': model_name in self.models,
            }
            
            if stored:
                info['metrics'] = stored.get('metrics')
                info['last_trained'] = stored.get('last_trained')
                info['training_duration_seconds'] = stored.get('training_duration_seconds')
            
            result.append(info)
        
        return result
    
    def get_model_evaluation(self, model_name: str) -> Optional[Dict[str, Any]]:
        """Get evaluation metrics for a model"""
        db = get_db()
        stored = db[MODELS_COLLECTION].find_one({'name': model_name})
        
        if stored and 'metrics' in stored:
            return {
                'name': model_name,
                'display_name': MODEL_REGISTRY[model_name]['display_name'],
                'metrics': stored['metrics'],
                'last_trained': stored.get('last_trained'),
                'status': self.training_status.get(model_name, ModelStatus.NOT_TRAINED).value
            }
        
        return None
    
    def train_model(
        self,
        model_name: str,
        min_user_ratings: int = 5,
        min_book_ratings: int = 5,
        test_size: float = 0.2,
        k: int = 10
    ) -> Dict[str, Any]:
        """
        Train a specific model synchronously
        
        Returns:
            Training results with metrics
        """
        if model_name not in MODEL_REGISTRY:
            raise ValueError(f"Unknown model: {model_name}")
        
        config = MODEL_REGISTRY[model_name]
        self.training_status[model_name] = ModelStatus.TRAINING
        self.clear_logs(model_name)
        
        start_time = datetime.now()
        db = get_db()
        
        try:
            self.add_log(model_name, f"🚀 Bắt đầu training {config['display_name']}...")
            
            # Load and clean data
            self.add_log(model_name, "Đang tải và làm sạch dữ liệu...")
            books_df, ratings_df = get_clean_data(
                min_user_ratings=min_user_ratings,
                min_book_ratings=min_book_ratings
            )
            self.add_log(model_name, f"Đã tải {len(books_df):,} sách và {len(ratings_df):,} ratings")
            
            # Split data
            self.add_log(model_name, f"🔀 Chia train/test với test_size={test_size}...")
            train_df, test_df = stratified_user_split(ratings_df, test_size=test_size)
            self.add_log(model_name, f"Train: {len(train_df):,} | Test: {len(test_df):,} ratings")
            
            # Train model
            model_class = config['class']
            self.add_log(model_name, "🧠 Đang huấn luyện model...")
            
            if model_name == 'user_based_cf':
                model = model_class(n_neighbors=50)
                self.add_log(model_name, "  → Khởi tạo User-Based CF với n_neighbors=50")
                model.fit(train_df)
            elif model_name == 'item_based_cf':
                model = model_class(n_neighbors=50)
                self.add_log(model_name, "  → Khởi tạo Item-Based CF với n_neighbors=50")
                model.fit(train_df)
            elif model_name == 'content_based':
                model = model_class(max_features=5000)
                self.add_log(model_name, "  → Khởi tạo Content-Based với max_features=5000")
                model.fit(books_df)
            elif model_name == 'hybrid':
                model = model_class(user_cf_weight=0.3, item_cf_weight=0.3, content_weight=0.4)
                self.add_log(model_name, "  → Khởi tạo Hybrid (user=0.3, item=0.3, content=0.4)")
                model.fit(train_df, books_df)
            
            self.add_log(model_name, "Hoàn thành training model")
            
            # Evaluate
            self.add_log(model_name, f"Đang đánh giá model với k={k}...")
            metrics = full_evaluation(model, test_df, k=k, rating_sample_size=2000, rec_n_users=200)
            self.add_log(model_name, f"RMSE: {metrics['rmse']:.4f} | MAE: {metrics['mae']:.4f}")
            self.add_log(model_name, f"Precision@{k}: {metrics['precision_at_k']:.4f} | Recall@{k}: {metrics['recall_at_k']:.4f}")
            
            # Save model
            self.add_log(model_name, "💾 Đang lưu model...")
            filepath = MODEL_SAVE_DIR / f"{model_name}.pkl"
            model.save(str(filepath))
            self.add_log(model_name, f"Đã lưu model tại {filepath}")
            
            # Store in memory
            self.models[model_name] = model
            self.training_status[model_name] = ModelStatus.TRAINED
            
            duration = (datetime.now() - start_time).total_seconds()
            
            # Save to database
            model_doc = {
                'name': model_name,
                'display_name': config['display_name'],
                'status': ModelStatus.TRAINED.value,
                'metrics': {
                    'rmse': metrics['rmse'],
                    'mae': metrics['mae'],
                    'precision_at_k': metrics['precision_at_k'],
                    'recall_at_k': metrics['recall_at_k'],
                    'k_value': k
                },
                'last_trained': datetime.now(),
                'training_duration_seconds': duration
            }
            
            db[MODELS_COLLECTION].update_one(
                {'name': model_name},
                {'$set': model_doc},
                upsert=True
            )
            
            # Save training history
            history_doc = {
                'model_name': model_name,
                'started_at': start_time,
                'completed_at': datetime.now(),
                'status': ModelStatus.TRAINED.value,
                'metrics': model_doc['metrics'],
                'error_message': None
            }
            db[TRAINING_HISTORY_COLLECTION].insert_one(history_doc)
            
            self.add_log(model_name, f"🎉 Training hoàn thành trong {duration:.2f} giây!")
            
            return {
                'success': True,
                'model_name': model_name,
                'duration_seconds': duration,
                'metrics': model_doc['metrics']
            }
            
        except Exception as e:
            self.add_log(model_name, f"❌ Lỗi: {str(e)}", level="error")
            self.training_status[model_name] = ModelStatus.FAILED
            
            # Save failure to database
            db[MODELS_COLLECTION].update_one(
                {'name': model_name},
                {'$set': {'status': ModelStatus.FAILED.value}},
                upsert=True
            )
            
            # Save to history
            db[TRAINING_HISTORY_COLLECTION].insert_one({
                'model_name': model_name,
                'started_at': start_time,
                'completed_at': datetime.now(),
                'status': ModelStatus.FAILED.value,
                'metrics': None,
                'error_message': str(e)
            })
            
            return {
                'success': False,
                'model_name': model_name,
                'error': str(e)
            }
    
    async def train_model_async(self, model_name: str, **kwargs) -> Dict[str, Any]:
        """Train model asynchronously"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.train_model(model_name, **kwargs))
    
    def get_training_history(self, model_name: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get training history for a model or all models"""
        db = get_db()
        
        query = {}
        if model_name:
            query['model_name'] = model_name
        
        cursor = db[TRAINING_HISTORY_COLLECTION].find(query).sort('started_at', -1).limit(limit)
        
        history = []
        for doc in cursor:
            doc['_id'] = str(doc['_id'])
            history.append(doc)
        
        return history
    
    def recommend(
        self,
        user_id: int,
        model_name: str = 'hybrid',
        n: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recommendations using a specific model"""
        model = self.get_model(model_name)
        
        if model is None:
            raise ValueError(f"Model {model_name} not trained or loaded")
        
        recommendations = model.recommend(user_id, n=n, exclude_rated=True)
        
        # Get book details
        db = get_db()
        result = []
        
        for isbn, score in recommendations:
            book = db['books'].find_one({'_id': isbn})
            if book:
                result.append({
                    'isbn': isbn,
                    'title': book.get('title'),
                    'author': book.get('author'),
                    'image_url': book.get('image_url_l'),
                    'avg_rating': book.get('avg_rating'),
                    'rating_count': book.get('rating_count'),
                    'predicted_rating': round(score, 2)
                })
        
        return result
    
    def search_books(self, query: str, n: int = 20) -> List[Dict[str, Any]]:
        """
        Search for books using semantic similarity (Content-Based)
        """
        model = self.get_model('content_based')
        
        if model is None:
            # Fallback if model not loaded
            return []
            
        if not hasattr(model, 'search_by_content'):
            return []
            
        results = model.search_by_content(query, n=n)
        
        # Get book details
        db = get_db()
        formatted_results = []
        
        for isbn, score in results:
            book = db[BOOKS_COLLECTION].find_one({'_id': isbn})
            if book:
                formatted_results.append({
                    'isbn': isbn,
                    'title': book.get('title'),
                    'author': book.get('author'),
                    'image_url': book.get('image_url_l'),
                    'similarity_score': round(score, 4),
                    'source': 'semantic_search'
                })
                
        return formatted_results


# Global instance
model_manager = ModelManager()


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky - Model Manager Demo")
    print("=" * 50)
    
    manager = ModelManager()
    
    # Show all models
    print("\nAll models:")
    for model in manager.get_all_models_info():
        print(f"  {model['name']}: {model['status']}")
    
    # Train a model
    print("\nTraining User-Based CF...")
    result = manager.train_model('user_based_cf')
    print(f"Result: {result}")
