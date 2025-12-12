"""
Hybrid Recommendation Model
Combines Collaborative Filtering and Content-Based approaches
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import joblib
import gc
import logging
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import MODEL_SAVE_DIR
from models.collaborative_filtering import UserBasedCF, ItemBasedCF
from models.content_based import ContentBasedFiltering
from data.data_cleaning import get_clean_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HybridModel:
    """
    Hybrid Recommendation Model
    Combines predictions from multiple models using weighted averaging
    """
    
    def __init__(
        self,
        user_cf_weight: float = 0.3,
        item_cf_weight: float = 0.3,
        content_weight: float = 0.4,
        n_neighbors: int = 50
    ):
        """
        Initialize hybrid model with weights for each component
        """
        self.user_cf_weight = user_cf_weight
        self.item_cf_weight = item_cf_weight
        self.content_weight = content_weight
        
        # Normalize weights
        total = user_cf_weight + item_cf_weight + content_weight
        self.user_cf_weight /= total
        self.item_cf_weight /= total
        self.content_weight /= total
        
        self.user_cf = UserBasedCF(n_neighbors=n_neighbors)
        self.item_cf = ItemBasedCF(n_neighbors=n_neighbors)
        self.content_based = ContentBasedFiltering()
        
        self.ratings_df = None
        self.books_df = None
        self.user_liked_items = {}  # Optimization: Store filtered liked items
        self.is_trained = False
        
    def fit(
        self,
        ratings_df: pd.DataFrame,
        books_df: pd.DataFrame
    ) -> 'HybridModel':
        """
        Train all component models
        """
        logger.info("Training Hybrid model...")
        start_time = datetime.now()
        
        # Memory Optimization: Create lightweight lookup for content-based fallback
        # instead of storing the entire ratings_df
        logger.info("Optimizing memory: Indexing high-rated items...")
        high_ratings = ratings_df[ratings_df['rating'] >= 4.0]
        self.user_liked_items = high_ratings.groupby('user_id')['isbn'].apply(list).to_dict()
        
        # Train User-Based CF
        logger.info("Training User-Based CF component...")
        self.user_cf.fit(ratings_df)
        
        # Train Item-Based CF
        logger.info("Training Item-Based CF component...")
        self.item_cf.fit(ratings_df)
        
        # Train Content-Based
        logger.info("Training Content-Based component...")
        self.content_based.fit(books_df)
        
        # Release memory - Do NOT store raw DataFrames
        self.ratings_df = None
        self.books_df = None
        gc.collect()
        
        self.is_trained = True
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"Hybrid model trained in {duration:.2f}s")
        
        return self
    
    def predict(self, user_id: int, item_id: str) -> float:
        """
        Predict rating for a user-item pair using weighted combination
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        predictions = []
        weights = []
        
        # User-Based CF prediction
        try:
            user_pred = self.user_cf.predict(user_id, item_id)
            predictions.append(user_pred)
            weights.append(self.user_cf_weight)
        except Exception as e:
            logger.debug(f"User-Based CF prediction failed: {e}")
        
        # Item-Based CF prediction
        try:
            item_pred = self.item_cf.predict(user_id, item_id)
            predictions.append(item_pred)
            weights.append(self.item_cf_weight)
        except Exception as e:
            logger.debug(f"Item-Based CF prediction failed: {e}")
        
        # Content-Based (use average similarity to user's liked items)
        try:
            liked_items = self.user_liked_items.get(user_id, [])
            
            if liked_items and item_id in self.content_based.isbn_to_idx:
                # Get similarity to liked items
                item_idx = self.content_based.isbn_to_idx[item_id]
                similarities = []
                
                for liked in liked_items:
                    if liked in self.content_based.isbn_to_idx:
                        liked_idx = self.content_based.isbn_to_idx[liked]
                        sim = self.content_based.item_similarity[item_idx, liked_idx]
                        similarities.append(sim)
                
                if similarities:
                    # Convert similarity to rating scale (1-10)
                    # Previous: 1 + avg_sim * 9  -> Too aggressive for low sim (e.g. 0.05 -> 1.45 rating)
                    # New: Center around 7.0 (typical mean) with smaller variance
                    avg_sim = np.mean(similarities)
                    
                    # Scale: 0 similarity -> 5.0 rating (neutral)
                    # Max similarity 1.0 -> 10.0 rating
                    content_pred = 5.0 + (avg_sim * 5.0)
                    
                    predictions.append(content_pred)
                    weights.append(self.content_weight)
        except Exception as e:
            logger.debug(f"Content-Based prediction failed: {e}")
        
        if not predictions:
            return 5.0  # Default rating
        
        # Weighted average
        weights = np.array(weights)
        weights = weights / weights.sum()  # Renormalize
        
        return float(np.average(predictions, weights=weights))
    
    def recommend(
        self,
        user_id: int,
        n: int = 10,
        exclude_rated: bool = True
    ) -> List[Tuple[str, float]]:
        """
        Get top-n recommendations combining all models
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        # Get candidates from each model
        candidates = {}
        
        # User-Based CF recommendations
        try:
            user_recs = self.user_cf.recommend(user_id, n=n*2, exclude_rated=exclude_rated)
            for isbn, score in user_recs:
                if isbn not in candidates:
                    candidates[isbn] = {'user_cf': 0, 'item_cf': 0, 'content': 0}
                candidates[isbn]['user_cf'] = score
        except Exception as e:
            logger.debug(f"User-Based CF recommend failed: {e}")
        
        # Item-Based CF recommendations
        try:
            item_recs = self.item_cf.recommend(user_id, n=n*2, exclude_rated=exclude_rated)
            for isbn, score in item_recs:
                if isbn not in candidates:
                    candidates[isbn] = {'user_cf': 0, 'item_cf': 0, 'content': 0}
                candidates[isbn]['item_cf'] = score
        except Exception as e:
            logger.debug(f"Item-Based CF recommend failed: {e}")
        
        # Content-Based recommendations
        try:
            # Optimized lookup
            liked_items = self.user_liked_items.get(user_id, [])
            
            if liked_items:
                content_recs = self.content_based.recommend_for_user(
                    liked_items,
                    n=n*2,
                    exclude_items=None  # Optimized: Don't exclude rated items to save memory/complexity
                )
                for isbn, score in content_recs:
                    if isbn not in candidates:
                        candidates[isbn] = {'user_cf': 0, 'item_cf': 0, 'content': 0}
                    candidates[isbn]['content'] = score * 10  # Scale to rating range
        except Exception as e:
            logger.debug(f"Content-Based recommend failed: {e}")
        
        # Combine scores
        final_scores = []
        for isbn, scores in candidates.items():
            combined = (
                scores['user_cf'] * self.user_cf_weight +
                scores['item_cf'] * self.item_cf_weight +
                scores['content'] * self.content_weight
            )
            final_scores.append((isbn, combined))
        
        # Sort by combined score
        final_scores.sort(key=lambda x: x[1], reverse=True)
        
        return final_scores[:n]
    
    def get_similar_items(self, item_id: str, n: int = 10) -> List[Tuple[str, float]]:
        """
        Get similar items combining CF and Content-Based similarity
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        candidates = {}
        
        # Item-Based CF similarity
        try:
            item_similar = self.item_cf.get_similar_items(item_id, n=n*2)
            for isbn, score in item_similar:
                if isbn not in candidates:
                    candidates[isbn] = {'item_cf': 0, 'content': 0}
                candidates[isbn]['item_cf'] = score
        except Exception as e:
            logger.debug(f"Item-Based similarity failed: {e}")
        
        # Content-Based similarity
        try:
            content_similar = self.content_based.get_similar_items(item_id, n=n*2)
            for isbn, score in content_similar:
                if isbn not in candidates:
                    candidates[isbn] = {'item_cf': 0, 'content': 0}
                candidates[isbn]['content'] = score
        except Exception as e:
            logger.debug(f"Content-Based similarity failed: {e}")
        
        # Combine (equal weights for similarity)
        final_scores = []
        for isbn, scores in candidates.items():
            combined = (scores['item_cf'] + scores['content']) / 2
            final_scores.append((isbn, combined))
        
        final_scores.sort(key=lambda x: x[1], reverse=True)
        
        return final_scores[:n]
    
    def save(self, filepath: str = None):
        """Save model to disk using joblib"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "hybrid_model.pkl"
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        # Use joblib with compression
        joblib.dump(self, filepath, compress=3)
        
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str = None) -> 'HybridModel':
        """Load model from disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "hybrid_model.pkl"
        
        model = joblib.load(filepath)
        
        logger.info(f"Model loaded from {filepath}")
        return model


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky - Hybrid Recommendation Model")
    print("=" * 50)
    
    # Get clean data
    print("\nLoading and cleaning data...")
    books_df, ratings_df = get_clean_data(min_user_ratings=10, min_book_ratings=10)
    
    # Train Hybrid model
    print("\nTraining Hybrid model...")
    model = HybridModel(
        user_cf_weight=0.3,
        item_cf_weight=0.3,
        content_weight=0.4
    )
    model.fit(ratings_df, books_df)
    model.save()
    
    # Test recommendations
    sample_user = ratings_df['user_id'].iloc[0]
    print(f"\nTop 5 recommendations for user {sample_user}:")
    recs = model.recommend(sample_user, n=5)
    for isbn, score in recs:
        print(f"  {isbn}: {score:.2f}")
    
    # Test similar items
    sample_book = ratings_df['isbn'].iloc[0]
    print(f"\nTop 5 similar items to {sample_book}:")
    similar = model.get_similar_items(sample_book, n=5)
    for isbn, score in similar:
        print(f"  {isbn}: {score:.3f}")
