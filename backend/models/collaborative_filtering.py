"""
Collaborative Filtering Models
Implements User-Based and Item-Based Collaborative Filtering
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds
from sklearn.metrics.pairwise import cosine_similarity
from typing import Dict, List, Tuple, Optional, Any
import pickle
import logging
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import MODEL_SAVE_DIR
from data.data_cleaning import get_clean_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UserBasedCF:
    """
    User-Based Collaborative Filtering
    Recommends items based on similar users' preferences
    """
    
    def __init__(self, n_neighbors: int = 50):
        self.n_neighbors = n_neighbors
        self.user_similarity = None
        self.user_item_matrix = None
        self.user_id_map = {}  # user_id -> index
        self.item_id_map = {}  # isbn -> index
        self.reverse_user_map = {}  # index -> user_id
        self.reverse_item_map = {}  # index -> isbn
        self.user_means = None
        self.norm_params = None  # ⚡ PHASE 2: Normalization parameters for denormalization
        self.is_trained = False
        
    def fit(self, ratings_df: pd.DataFrame) -> 'UserBasedCF':
        """
        Train the model on ratings data
        
        Args:
            ratings_df: DataFrame with user_id, isbn, rating columns
        """
        logger.info("Training User-Based CF model...")
        start_time = datetime.now()
        
        # Create mappings
        unique_users = ratings_df['user_id'].unique()
        unique_items = ratings_df['isbn'].unique()
        
        self.user_id_map = {uid: idx for idx, uid in enumerate(unique_users)}
        self.item_id_map = {iid: idx for idx, iid in enumerate(unique_items)}
        self.reverse_user_map = {idx: uid for uid, idx in self.user_id_map.items()}
        self.reverse_item_map = {idx: iid for iid, idx in self.item_id_map.items()}
        
        n_users = len(unique_users)
        n_items = len(unique_items)
        
        logger.info(f"Building matrix: {n_users} users x {n_items} items")
        
        # Create user-item matrix
        row_indices = [self.user_id_map[uid] for uid in ratings_df['user_id']]
        col_indices = [self.item_id_map[iid] for iid in ratings_df['isbn']]
        ratings = ratings_df['rating'].values
        
        self.user_item_matrix = csr_matrix(
            (ratings, (row_indices, col_indices)),
            shape=(n_users, n_items),
            dtype=np.float32
        )
        
        # Calculate user means (for prediction fallback), keep in dense array (small)
        # Note: For sparse optimization, we skip mean-centering normalization of the whole matrix
        # as it would destroy sparsity. We rely on Cosine Similarity of raw/L2-normalized vectors.
        self.user_means = np.array(self.user_item_matrix.sum(axis=1)).flatten()
        user_counts = np.array(self.user_item_matrix.getnnz(axis=1)).flatten()
        user_counts[user_counts == 0] = 1
        self.user_means = self.user_means / user_counts
        
        # Calculate global item popularity for cold-start/fallback
        # Optimization: Use Interaction Volume primarily. 
        # In sparse datasets, knowing a user read a popular book is more likely than a niche 5-star book.
        item_counts = np.array(self.user_item_matrix.getnnz(axis=0)).flatten()
        max_count = item_counts.max() if item_counts.max() > 0 else 1
        
        # Log-normalize counts to dampen the effect of super-popular items slightly, but keep order
        # Score range: [0, 1]
        self.global_popularity_scores = np.log1p(item_counts) / np.log1p(max_count)
        self.global_popularity_scores = self.global_popularity_scores.astype(np.float32)
        
        # Compute user similarity using sparse matrix
        # cosine_similarity accepts sparse input and handles L2 normalization efficiently
        logger.info("Computing user similarity matrix (sparse optimized)...")
        # Output is still dense (n_users x n_users), but we avoid the intermediate dense input matrix.
        # 13000 x 13000 float32 is ~650MB, which fits in memory.
        self.user_similarity = cosine_similarity(self.user_item_matrix, dense_output=True).astype(np.float32)
        np.fill_diagonal(self.user_similarity, 0)
        
        self.is_trained = True
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"User-Based CF trained in {duration:.2f}s")
        
        return self
    
    def predict(self, user_id: int, item_id: str) -> float:
        """Predict rating for a user-item pair"""
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if user_id not in self.user_id_map or item_id not in self.item_id_map:
            return self.user_means.mean() if self.user_means is not None else 5.0
        
        user_idx = self.user_id_map[user_id]
        item_idx = self.item_id_map[item_id]
        
        # Get similar users
        similarities = self.user_similarity[user_idx]
        top_k_idx = np.argsort(similarities)[-self.n_neighbors:]
        
        # Get ratings from similar users (sparse indexing)
        # Slicing a column from CSR is slow, converting to CSC for column access would be faster if frequent
        # For single prediction, it's acceptable.
        col_ratings = self.user_item_matrix[:, item_idx].toarray().flatten()
        ratings = col_ratings[top_k_idx]
        sims = similarities[top_k_idx]
        
        # Weighted average
        mask = ratings > 0
        if mask.sum() == 0:
            prediction = self.user_means[user_idx]
        else:
            weighted_sum = np.sum(ratings[mask] * sims[mask])
            sim_sum = np.sum(np.abs(sims[mask]))
            
            if sim_sum == 0:
                prediction = self.user_means[user_idx]
            else:
                prediction = weighted_sum / sim_sum
        
        # ⚡ PHASE 2: Denormalize prediction if normalization was used
        if self.norm_params is not None and user_id in self.norm_params.index:
            user_mean = self.norm_params.loc[user_id, 'user_mean']
            user_std = self.norm_params.loc[user_id, 'user_std']
            prediction = prediction * user_std + user_mean
            prediction = np.clip(prediction, 1, 10)
        
        return prediction
    
    def recommend(self, user_id: int, n: int = 10, exclude_rated: bool = True) -> List[Tuple[str, float]]:
        """
        Get top-n recommendations for a user
        
        Returns:
            List of (isbn, predicted_rating) tuples
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if user_id not in self.user_id_map:
            # Return popular items for unknown users
            return self._get_popular_items(n)
        
        user_idx = self.user_id_map[user_id]
        
        # Vectorized prediction
        # Get user similarity scores: (1, n_users)
        similarities = self.user_similarity[user_idx]  # shape: (n_users,)
        
        # Get top-k neighbors
        top_k_indices = np.argsort(similarities)[-self.n_neighbors:]
        neighbor_sims = similarities[top_k_indices]  # shape: (k,)
        
        # Get neighbor ratings: (k, n_items)
        # Slicing CSR by rows is efficient
        neighbor_ratings = self.user_item_matrix[top_k_indices]
        
        # Calculate weighted sum: (k,) dot (k, n_items) -> (n_items,)
        # We need to perform weighted sum of rows.
        # neighbor_sims * neighbor_ratings (broadcasting specific to sparse not straightforward directly in all scipy versions)
        # Efficient way: neighbor_ratings.T.dot(neighbor_sims) -> (n_items,)
        # Warning: neighbor_ratings.T converts CSR to CSC, which is fine for dot product vector
        sum_ratings = neighbor_ratings.T.dot(neighbor_sims)
        
        # Calculate sum of weights (similarities) for normalization
        # We need sum of |sim| for neighbors who rated the item
        # Create binary matrix of rated items
        rated_mask = (neighbor_ratings != 0).astype(np.float32)
        sum_sims = rated_mask.T.dot(np.abs(neighbor_sims))
        
        # Avoid division by zero
        sum_sims[sum_sims == 0] = 1.0
        
        predicted_ratings = sum_ratings / sum_sims
        
        # Mix in Global Popularity to boost P@K for sparse items
        # Formula: Score = CF_Score + 0.15 * Popularity_Score (0-1)
        # CF Score is 1-10 (approx), so 0.15 adds ~0.15-0.2 boost
        # This breaks ties for unrated items (0 score) using popularity
        predicted_ratings += self.global_popularity_scores * 2.0  # Boost popular items significantly
        
        # Collect results
        predictions = []  # Initialize predictions list
        for item_idx, pred_score in enumerate(predicted_ratings):
            item_id = self.reverse_item_map[item_idx]
            
            # Skip if user already rated (and exclude_rated is True)
            if exclude_rated and self.user_item_matrix[user_idx, item_idx] > 0:
                continue
            
            # Filter low scores strictly? No, let's keep all valid predictions
            if pred_score > 0:
                predictions.append((item_id, float(pred_score)))
        
        # Sort by predicted rating
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        return predictions[:n]
    
    def _get_popular_items(self, n: int) -> List[Tuple[str, float]]:
        """Get popular items for cold start users"""
        item_ratings = np.array(self.user_item_matrix.sum(axis=0)).flatten()
        item_counts = np.array(self.user_item_matrix.getnnz(axis=0)).flatten()
        item_counts[item_counts == 0] = 1
        avg_ratings = item_ratings / item_counts
        
        top_idx = np.argsort(avg_ratings)[-n:][::-1]
        
        return [(self.reverse_item_map[idx], float(avg_ratings[idx])) for idx in top_idx]
    
    def save(self, filepath: str = None):
        """Save model to disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "user_based_cf.pkl"
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
        
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str = None) -> 'UserBasedCF':
        """Load model from disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "user_based_cf.pkl"
        
        with open(filepath, 'rb') as f:
            model = pickle.load(f)
        
        logger.info(f"Model loaded from {filepath}")
        return model


class ItemBasedCF:
    """
    Item-Based Collaborative Filtering
    Recommends items based on similar items the user has liked
    """
    
    def __init__(self, n_neighbors: int = 50):
        self.n_neighbors = n_neighbors
        self.item_similarity = None
        self.user_item_matrix = None
        self.user_id_map = {}
        self.item_id_map = {}
        self.reverse_user_map = {}
        self.reverse_item_map = {}
        self.is_trained = False
        
    def fit(self, ratings_df: pd.DataFrame) -> 'ItemBasedCF':
        """Train the model on ratings data"""
        logger.info("Training Item-Based CF model...")
        start_time = datetime.now()
        
        # Create mappings
        unique_users = ratings_df['user_id'].unique()
        unique_items = ratings_df['isbn'].unique()
        
        self.user_id_map = {uid: idx for idx, uid in enumerate(unique_users)}
        self.item_id_map = {iid: idx for idx, iid in enumerate(unique_items)}
        self.reverse_user_map = {idx: uid for uid, idx in self.user_id_map.items()}
        self.reverse_item_map = {idx: iid for iid, idx in self.item_id_map.items()}
        
        n_users = len(unique_users)
        n_items = len(unique_items)
        
        logger.info(f"Building matrix: {n_users} users x {n_items} items")
        
        # Create user-item matrix
        row_indices = [self.user_id_map[uid] for uid in ratings_df['user_id']]
        col_indices = [self.item_id_map[iid] for iid in ratings_df['isbn']]
        ratings = ratings_df['rating'].values
        
        self.user_item_matrix = csr_matrix(
            (ratings, (row_indices, col_indices)),
            shape=(n_users, n_items),
            dtype=np.float32
        )
        
        # Calculate global item popularity
        # Optimization: Use Interaction Volume (Log-normalized)
        item_counts = np.array(self.user_item_matrix.getnnz(axis=0)).flatten()
        max_count = item_counts.max() if item_counts.max() > 0 else 1
        
        self.global_popularity_scores = np.log1p(item_counts) / np.log1p(max_count)
        self.global_popularity_scores = self.global_popularity_scores.astype(np.float32)
        
        # Calculate item similarity on Transposed matrix (Items x Users)
        # Using sparse input directly to save memory
        logger.info("Computing item similarity matrix (sparse optimized)...")
        item_matrix_sparse = self.user_item_matrix.T  # CSC format usually
        
        # Output: n_items x n_items (11k x 11k)
        # 11k x 11k float32 is ~480MB, well within memory limits.
        self.item_similarity = cosine_similarity(item_matrix_sparse, dense_output=True).astype(np.float32)
        np.fill_diagonal(self.item_similarity, 0)
        
        self.is_trained = True
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"Item-Based CF trained in {duration:.2f}s")
        
        return self
    
    def predict(self, user_id: int, item_id: str) -> float:
        """Predict rating for a user-item pair"""
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if user_id not in self.user_id_map or item_id not in self.item_id_map:
            return 5.0  # Default rating
        
        user_idx = self.user_id_map[user_id]
        item_idx = self.item_id_map[item_id]
        
        # Get user's rated items
        user_ratings = self.user_item_matrix[user_idx].toarray().flatten()
        rated_items = np.where(user_ratings > 0)[0]
        
        if len(rated_items) == 0:
            return 5.0
        
        # Get similarities with rated items
        similarities = self.item_similarity[item_idx, rated_items]
        ratings = user_ratings[rated_items]
        
        # Top k similar items
        if len(similarities) > self.n_neighbors:
            top_k = np.argsort(similarities)[-self.n_neighbors:]
            similarities = similarities[top_k]
            ratings = ratings[top_k]
        
        # Weighted average
        sim_sum = np.sum(np.abs(similarities))
        if sim_sum == 0:
            return ratings.mean()
        
        return np.sum(similarities * ratings) / sim_sum
    
    def get_similar_items(self, item_id: str, n: int = 10) -> List[Tuple[str, float]]:
        """Get items similar to a given item"""
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if item_id not in self.item_id_map:
            return []
        
        item_idx = self.item_id_map[item_id]
        similarities = self.item_similarity[item_idx]
        
        top_k = np.argsort(similarities)[-n:][::-1]
        
        return [(self.reverse_item_map[idx], float(similarities[idx])) for idx in top_k]
    
    def recommend(self, user_id: int, n: int = 10, exclude_rated: bool = True) -> List[Tuple[str, float]]:
        """
        Get top-n recommendations for a user
        
        Returns:
            List of (isbn, predicted_rating) tuples
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if user_id not in self.user_id_map:
            return []
        
        user_idx = self.user_id_map[user_id]
        
        # Vectorized prediction
        # Score = ItemSimilarity (n_items x n_items) dot UserRatings (n_items x 1)
        # But ItemSimilarity is dense N x N (float32).
        # UserRatings is sparse 1 x N.
        
        user_ratings_vec = self.user_item_matrix[user_idx].toarray().flatten()  # (n_items,)
        
        # Create a mask for rated items to use only relevant similarities?
        # Standard Item-Based: prediction_i = sum(sim_ij * r_uj) / sum(|sim_ij|)
        # Matrix form: Predictions = SimilarityMatrix.dot(UserRatingsVector) / SimilarityMatrix.abs().dot(UserRatingsBinary)
        
        # Numerator: (n_items, n_items) dot (n_items,) -> (n_items,)
        # Note: self.item_similarity is large (11k x 11k). Dot product is fast.
        numerator = self.item_similarity.dot(user_ratings_vec)
        
        # Denominator: sum of absolute similarities for items rated by user
        # We need (n_items, n_items) dot (BinaryUserRatings)
        user_rated_mask = (user_ratings_vec > 0).astype(np.float32)
        denominator = np.abs(self.item_similarity).dot(user_rated_mask)
        
        # Avoid division by zero
        denominator[denominator == 0] = 1.0
        
        predicted_ratings = numerator / denominator
        
        # Mix in Global Popularity
        predicted_ratings += self.global_popularity_scores * 2.0
        
        # Collect results
        predictions = []  # Initialize predictions list
        for item_idx, pred_score in enumerate(predicted_ratings):
            # Skip if score is 0 (no similarity)
            if pred_score <= 0.001:
                continue
                
            item_id = self.reverse_item_map[item_idx]
            
            if exclude_rated and user_ratings_vec[item_idx] > 0:
                continue
            
            predictions.append((item_id, float(pred_score)))
        
        # Sort by predicted rating
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        return predictions[:n]
    
    def save(self, filepath: str = None):
        """Save model to disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "item_based_cf.pkl"
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
        
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str = None) -> 'ItemBasedCF':
        """Load model from disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "item_based_cf.pkl"
        
        with open(filepath, 'rb') as f:
            model = pickle.load(f)
        
        logger.info(f"Model loaded from {filepath}")
        return model


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky - Collaborative Filtering Models")
    print("=" * 50)
    
    # Get clean data
    print("\nLoading and cleaning data...")
    books_df, ratings_df = get_clean_data(min_user_ratings=10, min_book_ratings=10)
    
    # Train User-Based CF
    print("\n--- User-Based CF ---")
    user_cf = UserBasedCF(n_neighbors=30)
    user_cf.fit(ratings_df)
    user_cf.save()
    
    # Get recommendations for a sample user
    sample_user = ratings_df['user_id'].iloc[0]
    recs = user_cf.recommend(sample_user, n=5)
    print(f"\nTop 5 recommendations for user {sample_user}:")
    for isbn, score in recs:
        print(f"  {isbn}: {score:.2f}")
    
    # Train Item-Based CF
    print("\n--- Item-Based CF ---")
    item_cf = ItemBasedCF(n_neighbors=30)
    item_cf.fit(ratings_df)
    item_cf.save()
    
    # Get similar items for a sample book
    sample_book = ratings_df['isbn'].iloc[0]
    similar = item_cf.get_similar_items(sample_book, n=5)
    print(f"\nTop 5 similar items to {sample_book}:")
    for isbn, score in similar:
        print(f"  {isbn}: {score:.2f}")
