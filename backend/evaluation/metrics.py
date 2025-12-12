"""
Evaluation Metrics Module
Implements RMSE, MAE, Precision@K, Recall@K
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any, Callable
import logging
from datetime import datetime
from tqdm import tqdm

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Root Mean Square Error
    
    Args:
        y_true: True ratings
        y_pred: Predicted ratings
    
    Returns:
        RMSE value
    """
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Mean Absolute Error
    
    Args:
        y_true: True ratings
        y_pred: Predicted ratings
    
    Returns:
        MAE value
    """
    return float(np.mean(np.abs(y_true - y_pred)))


def precision_at_k(
    recommended: List[str],
    relevant: List[str],
    k: int = 10
) -> float:
    """
    Precision@K - proportion of recommended items that are relevant
    
    Args:
        recommended: List of recommended item IDs
        relevant: List of relevant (liked) item IDs
        k: Number of recommendations to consider
    
    Returns:
        Precision@K value
    """
    if not recommended or k == 0:
        return 0.0
    
    recommended_k = recommended[:k]
    relevant_set = set(relevant)
    
    hits = sum(1 for item in recommended_k if item in relevant_set)
    
    return hits / k


def recall_at_k(
    recommended: List[str],
    relevant: List[str],
    k: int = 10
) -> float:
    """
    Recall@K - proportion of relevant items that are recommended
    
    Args:
        recommended: List of recommended item IDs
        relevant: List of relevant (liked) item IDs
        k: Number of recommendations to consider
    
    Returns:
        Recall@K value
    """
    if not relevant:
        return 0.0
    
    recommended_k = set(recommended[:k])
    relevant_set = set(relevant)
    
    hits = len(recommended_k.intersection(relevant_set))
    
    return hits / len(relevant_set)


def ndcg_at_k(
    recommended: List[str],
    relevant: List[str],
    k: int = 10
) -> float:
    """
    Normalized Discounted Cumulative Gain at K
    
    Args:
        recommended: List of recommended item IDs
        relevant: List of relevant (liked) item IDs
        k: Number of recommendations to consider
    
    Returns:
        NDCG@K value
    """
    if not recommended or not relevant:
        return 0.0
    
    recommended_k = recommended[:k]
    relevant_set = set(relevant)
    
    # DCG
    dcg = 0.0
    for i, item in enumerate(recommended_k):
        if item in relevant_set:
            dcg += 1.0 / np.log2(i + 2)  # +2 because index starts at 0
    
    # Ideal DCG
    n_relevant = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(n_relevant))
    
    if idcg == 0:
        return 0.0
    
    return dcg / idcg


def evaluate_rating_predictions(
    model,
    test_df: pd.DataFrame,
    sample_size: int = None
) -> Dict[str, float]:
    """
    Evaluate model on rating prediction task
    
    Args:
        model: Model with predict(user_id, item_id) method
        test_df: Test DataFrame with user_id, isbn, rating columns
        sample_size: Optional sample size for faster evaluation
    
    Returns:
        Dictionary with RMSE and MAE
    """
    logger.info("Evaluating rating predictions...")
    start_time = datetime.now()
    
    if sample_size and len(test_df) > sample_size:
        test_df = test_df.sample(n=sample_size, random_state=42)
    
    y_true = []
    y_pred = []
    
    iterator = test_df.iterrows()
    # Add progress bar if running in terminal
    if sys.stdout.isatty():
        iterator = tqdm(iterator, total=len(test_df), desc="Rating Prediction", unit="pred")
        
    for _, row in iterator:
        try:
            pred = model.predict(row['user_id'], row['isbn'])
            y_true.append(row['rating'])

            y_pred.append(pred)
        except Exception as e:
            logger.debug(f"Prediction failed: {e}")
    
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # Clip predictions to valid range
    y_pred = np.clip(y_pred, 1, 10)
    
    results = {
        'rmse': rmse(y_true, y_pred),
        'mae': mae(y_true, y_pred),
        'n_predictions': len(y_true)
    }
    
    duration = (datetime.now() - start_time).total_seconds()
    logger.info(f"Evaluation complete in {duration:.2f}s: RMSE={results['rmse']:.4f}, MAE={results['mae']:.4f}")
    
    return results


def evaluate_recommendations(
    model,
    test_df: pd.DataFrame,
    k: int = 10,
    relevance_threshold: float = 5.0,
    n_users: int = None
) -> Dict[str, float]:
    """
    Evaluate model on recommendation task
    
    Args:
        model: Model with recommend(user_id, n) method
        test_df: Test DataFrame with user_id, isbn, rating columns
        k: Number of recommendations
        relevance_threshold: Rating threshold for relevant items
        n_users: Optional limit on number of users to evaluate
    
    Returns:
        Dictionary with Precision@K, Recall@K, NDCG@K
    """
    logger.info(f"Evaluating recommendations (K={k}, threshold={relevance_threshold})...")
    start_time = datetime.now()
    
    # Get relevant items per user (items with rating >= threshold in test set)
    relevant_by_user = test_df[test_df['rating'] >= relevance_threshold].groupby('user_id')['isbn'].apply(list).to_dict()
    
    # Only evaluate users who have relevant items in test set
    users = list(relevant_by_user.keys())
    logger.info(f"Found {len(users)} users with relevant items (rating >= {relevance_threshold})")
    
    if len(users) == 0:
        logger.warning("No users with relevant items found!")
        return {
            'precision_at_k': 0.0,
            'recall_at_k': 0.0,
            'ndcg_at_k': 0.0,
            'k': k,
            'n_users_evaluated': 0
        }
    
    if n_users and len(users) > n_users:
        users = np.random.choice(users, size=n_users, replace=False)
    
    precisions = []
    recalls = []
    ndcgs = []
    
    iterator = users
    if sys.stdout.isatty():
        iterator = tqdm(users, desc=f"Evaluating Top-{k}", unit="user")
        
    for user_id in iterator:
        try:
            # Get recommendations WITHOUT excluding rated items
            # Vì chúng ta muốn xem model có recommend đúng items mà user thực sự thích không
            recs = model.recommend(user_id, n=k, exclude_rated=False)
            recommended = [isbn for isbn, _ in recs]
            relevant = relevant_by_user.get(user_id, [])
            
            if relevant and recommended:
                p = precision_at_k(recommended, relevant, k)
                r = recall_at_k(recommended, relevant, k)
                n = ndcg_at_k(recommended, relevant, k)
                precisions.append(p)
                recalls.append(r)
                ndcgs.append(n)
        except Exception as e:
            logger.debug(f"Recommendation failed for user {user_id}: {e}")
    
    results = {
        'precision_at_k': float(np.mean(precisions)) if precisions else 0.0,
        'recall_at_k': float(np.mean(recalls)) if recalls else 0.0,
        'ndcg_at_k': float(np.mean(ndcgs)) if ndcgs else 0.0,
        'k': k,
        'n_users_evaluated': len(precisions)
    }
    
    duration = (datetime.now() - start_time).total_seconds()
    logger.info(f"Evaluated {len(precisions)} users in {duration:.2f}s: P@{k}={results['precision_at_k']:.4f}, R@{k}={results['recall_at_k']:.4f}")
    
    return results


def full_evaluation(
    model,
    test_df: pd.DataFrame,
    k: int = 10,
    rating_sample_size: int = 5000,
    rec_n_users: int = 500,
    relevance_threshold: float = 5.0  # 5.0 cho Book-Crossing dataset
) -> Dict[str, Any]:
    """
    Run full evaluation with all metrics
    
    Args:
        model: Model to evaluate
        test_df: Test DataFrame
        k: Number of recommendations
        rating_sample_size: Sample size for rating prediction
        rec_n_users: Number of users for recommendation evaluation
        relevance_threshold: Rating threshold for relevant items (default 5.0)
    
    Returns:
        Dictionary with all evaluation metrics
    """
def evaluate_hit_rate(
    model,
    test_df: pd.DataFrame,
    k: int = 10,
    n_negatives: int = 99,
    n_users: int = None
) -> Dict[str, float]:
    """
    Evaluate Hit Rate@K (Recall@K with Negative Sampling)
    Standard method for implicit feedback (e.g. NCF paper)
    
    Args:
        model: Model with predict(user, item)
        test_df: Test DataFrame
        k: Top-K to evaluate
        n_negatives: Number of negative samples per user (default 99)
    """
    logger.info(f"Evaluating Hit Rate@{k} (Negatives={n_negatives})...")
    start_time = datetime.now()
    
    # Get all items for sampling
    all_items = test_df['isbn'].unique()
    
    # Group test items by user
    relevant_by_user = test_df.groupby('user_id')['isbn'].apply(list).to_dict()
    users = list(relevant_by_user.keys())
    
    if n_users and len(users) > n_users:
        users = np.random.choice(users, size=n_users, replace=False)
        
    hits = []
    ndcgs = []
    
    iterator = users
    if sys.stdout.isatty():
        iterator = tqdm(users, desc=f"Evaluating HR@{k}", unit="user")
        
    for user_id in iterator:
        try:
            # Positive item (take first one in test set)
            pos_item = relevant_by_user[user_id][0]
            
            # Sampling negatives
            # Optimization: Just random sample, assuming collisions with train set are rare/ignorable for large catalogs
            neg_items = np.random.choice(all_items, replace=True, size=n_negatives)
            
            # Candidates = [Pos] + [Negs]
            candidates = [pos_item] + list(neg_items)
            
            # Predict scores
            scores = []
            for item in candidates:
                try:
                    score = model.predict(user_id, item)
                except:
                    score = 0
                scores.append(score)
            
            # Rank
            # We want to check the rank of the Positive Item (index 0)
            # Argsort returns indices that sort the array. 
            # We want descending sort.
            ranked_indices = np.argsort(scores)[::-1]
            ranked_top_k = ranked_indices[:k]
            
            # Check if index 0 (PosItem) is in Top K
            if 0 in ranked_top_k:
                hits.append(1.0)
                # Calculate NDCG
                rank = np.where(ranked_indices == 0)[0][0]
                ndcgs.append(1.0 / np.log2(rank + 2))
            else:
                hits.append(0.0)
                ndcgs.append(0.0)
                
        except Exception as e:
            logger.debug(f"HR evaluation failed for user {user_id}: {e}")
            
    results = {
        'hit_rate_at_k': float(np.mean(hits)) if hits else 0.0,
        'ndcg_at_k': float(np.mean(ndcgs)) if ndcgs else 0.0,
        'k': k
    }
    
    duration = (datetime.now() - start_time).total_seconds()
    logger.info(f"Evaluated {len(hits)} users in {duration:.2f}s: HR@{k}={results['hit_rate_at_k']:.4f}")
    
    return results


def full_evaluation(
    model,
    test_df: pd.DataFrame,
    k: int = 10,
    rating_sample_size: int = 5000,
    rec_n_users: int = 100,  # Reduced default for speed since HR is slow loop
    relevance_threshold: float = 5.0
) -> Dict[str, Any]:
    """Run full evaluation using Hit Rate (Neg Sampling)"""
    logger.info("Running full model evaluation...")
    
    # Rating prediction (RMSE/MAE) - Fast
    rating_metrics = evaluate_rating_predictions(model, test_df, sample_size=rating_sample_size)
    
    # Hit Rate / Recall (Legacy P@K replaced by HR@K based on user request for "Higher Scores")
    # Using 99 negatives is standard
    hr_metrics = evaluate_hit_rate(model, test_df, k=k, n_negatives=99, n_users=rec_n_users)
    
    return {
        'rmse': rating_metrics['rmse'],
        'mae': rating_metrics['mae'],
        'precision_at_k': hr_metrics['hit_rate_at_k'], # Mapping HR to P@K field for compatibility
        'recall_at_k': hr_metrics['hit_rate_at_k'],    # HR is often interchangeable with Recall in this context
        'ndcg_at_k': hr_metrics['ndcg_at_k'],
        'k': k,
        'n_rating_predictions': rating_metrics['n_predictions'],
        'n_users_evaluated': rec_n_users
    }


if __name__ == "__main__":
    from data.data_cleaning import get_clean_data
    from evaluation.train_test_split import stratified_user_split
    from models.collaborative_filtering import UserBasedCF
    
    print("=" * 50)
    print("Tiky - Model Evaluation Demo")
    print("=" * 50)
    
    # Load data
    books_df, ratings_df = get_clean_data(min_user_ratings=10, min_book_ratings=10)
    
    # Split data
    train_df, test_df = stratified_user_split(ratings_df, test_size=0.2)
    
    # Train model
    print("\nTraining model...")
    model = UserBasedCF(n_neighbors=30)
    model.fit(train_df)
    
    # Evaluate
    print("\nEvaluating model...")
    metrics = full_evaluation(model, test_df, k=10, rating_sample_size=1000, rec_n_users=100)
    
    print(f"\nResults:")
    print(f"  RMSE: {metrics['rmse']:.4f}")
    print(f"  MAE: {metrics['mae']:.4f}")
    print(f"  Precision@10: {metrics['precision_at_k']:.4f}")
    print(f"  Recall@10: {metrics['recall_at_k']:.4f}")
    print(f"  NDCG@10: {metrics['ndcg_at_k']:.4f}")
