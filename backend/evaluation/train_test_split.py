"""
Train-Test Split Module
Provides stratified splitting to avoid domain shift
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Tuple
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def stratified_user_split(
    ratings_df: pd.DataFrame,
    test_size: float = 0.2,
    min_train_per_user: int = 1,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split ratings data with stratification by user.
    Ensures each user has ratings in both train and test sets.
    
    Args:
        ratings_df: DataFrame with user_id, isbn, rating columns
        test_size: Proportion of data for test set (default 0.2)
        min_train_per_user: Minimum ratings per user in train set
        random_state: Random seed for reproducibility
    
    Returns:
        Tuple of (train_df, test_df)
    """
    np.random.seed(random_state)
    
    logger.info(f"Splitting data: {len(ratings_df)} ratings, test_size={test_size}")
    
    train_indices = []
    test_indices = []
    
    # Group by user
    for user_id, group in ratings_df.groupby('user_id'):
        indices = group.index.tolist()
        n_ratings = len(indices)
        
        if n_ratings < min_train_per_user + 1:
            # Not enough ratings, put all in train
            train_indices.extend(indices)
            continue
        
        # Shuffle indices
        np.random.shuffle(indices)
        
        # Calculate split
        n_test = max(1, int(n_ratings * test_size))
        n_train = n_ratings - n_test
        
        # Ensure minimum train ratings
        if n_train < min_train_per_user:
            n_train = min_train_per_user
            n_test = n_ratings - n_train
        
        train_indices.extend(indices[:n_train])
        test_indices.extend(indices[n_train:])
    
    train_df = ratings_df.loc[train_indices].reset_index(drop=True)
    test_df = ratings_df.loc[test_indices].reset_index(drop=True)
    
    logger.info(f"Split complete: {len(train_df)} train, {len(test_df)} test")
    logger.info(f"Train users: {train_df['user_id'].nunique()}, Test users: {test_df['user_id'].nunique()}")
    
    # Verify no domain shift
    train_users = set(train_df['user_id'].unique())
    test_users = set(test_df['user_id'].unique())
    overlap = len(train_users.intersection(test_users))
    logger.info(f"User overlap: {overlap}/{len(test_users)} test users in train ({overlap/len(test_users)*100:.1f}%)")
    
    return train_df, test_df


def temporal_split(
    ratings_df: pd.DataFrame,
    test_size: float = 0.2
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split by timestamp (if available) - older ratings for train, newer for test
    Falls back to random split if no timestamp column
    """
    if 'timestamp' in ratings_df.columns:
        ratings_df = ratings_df.sort_values('timestamp')
        split_idx = int(len(ratings_df) * (1 - test_size))
        train_df = ratings_df.iloc[:split_idx].reset_index(drop=True)
        test_df = ratings_df.iloc[split_idx:].reset_index(drop=True)
    else:
        # Random split
        logger.warning("No timestamp column, using stratified user split instead")
        train_df, test_df = stratified_user_split(ratings_df, test_size)
    
    return train_df, test_df


def cold_start_split(
    ratings_df: pd.DataFrame,
    cold_start_ratio: float = 0.1,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Create a split that includes cold-start users (users only in test)
    
    Returns:
        Tuple of (train_df, test_warm_df, test_cold_df)
    """
    np.random.seed(random_state)
    
    unique_users = ratings_df['user_id'].unique()
    n_cold = int(len(unique_users) * cold_start_ratio)
    
    # Select cold-start users
    cold_users = np.random.choice(unique_users, size=n_cold, replace=False)
    cold_user_set = set(cold_users)
    
    # Split data
    cold_df = ratings_df[ratings_df['user_id'].isin(cold_user_set)]
    warm_df = ratings_df[~ratings_df['user_id'].isin(cold_user_set)]
    
    # Split warm users
    train_df, test_warm_df = stratified_user_split(warm_df, test_size=0.2, random_state=random_state)
    
    logger.info(f"Cold-start split: {len(train_df)} train, {len(test_warm_df)} test warm, {len(cold_df)} test cold")
    
    return train_df, test_warm_df, cold_df


if __name__ == "__main__":
    from data.data_cleaning import get_clean_data
    
    print("=" * 50)
    print("Tiky - Train-Test Split Demo")
    print("=" * 50)
    
    books_df, ratings_df = get_clean_data()
    
    print(f"\nOriginal data: {len(ratings_df)} ratings")
    
    train_df, test_df = stratified_user_split(ratings_df, test_size=0.2)
    
    print(f"\nStratified split:")
    print(f"  Train: {len(train_df)} ratings")
    print(f"  Test: {len(test_df)} ratings")
