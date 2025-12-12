"""
Data Cleaning Module
Handles missing values, normalization, duplicates, and outliers
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Tuple, Dict, Any
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_db, BOOKS_COLLECTION, RATINGS_COLLECTION, USERS_COLLECTION

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_dataframes() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load books and ratings from MongoDB into DataFrames"""
    db = get_db()
    
    books_df = pd.DataFrame(list(db[BOOKS_COLLECTION].find()))
    ratings_df = pd.DataFrame(list(db[RATINGS_COLLECTION].find()))
    
    logger.info(f"Loaded {len(books_df)} books and {len(ratings_df)} ratings from MongoDB")
    
    return books_df, ratings_df


def analyze_missing_values(df: pd.DataFrame, name: str) -> Dict[str, Any]:
    """Analyze missing values in a DataFrame"""
    missing = df.isnull().sum()
    missing_pct = (missing / len(df)) * 100
    
    result = {
        "total_rows": len(df),
        "columns": {}
    }
    
    for col in df.columns:
        if missing[col] > 0:
            result["columns"][col] = {
                "missing_count": int(missing[col]),
                "missing_percent": round(float(missing_pct[col]), 2)
            }
    
    logger.info(f"{name} - Missing values analysis: {len(result['columns'])} columns with missing data")
    return result


def handle_missing_values(books_df: pd.DataFrame, ratings_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Handle missing values in both DataFrames"""
    logger.info("Handling missing values...")
    
    # Books: Fill missing text fields with "Unknown"
    books_df['title'] = books_df['title'].fillna("Unknown Title")
    books_df['author'] = books_df['author'].fillna("Unknown Author")
    books_df['publisher'] = books_df['publisher'].fillna("Unknown Publisher")
    
    # Books: Year - fill with median or drop invalid
    if 'year' in books_df.columns:
        valid_years = books_df['year'].dropna()
        valid_years = valid_years[(valid_years >= 1800) & (valid_years <= 2024)]
        if len(valid_years) > 0:
            median_year = int(valid_years.median())
            books_df['year'] = books_df['year'].apply(
                lambda x: x if pd.notna(x) and 1800 <= x <= 2024 else median_year
            )
    
    # Ratings: Drop rows with missing essential fields
    initial_ratings = len(ratings_df)
    ratings_df = ratings_df.dropna(subset=['user_id', 'isbn', 'rating'])
    logger.info(f"Dropped {initial_ratings - len(ratings_df)} ratings with missing values")
    
    return books_df, ratings_df


def remove_duplicates(books_df: pd.DataFrame, ratings_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Remove duplicate records"""
    logger.info("Removing duplicates...")
    
    # Books: Remove duplicate ISBNs (keep first)
    initial_books = len(books_df)
    books_df = books_df.drop_duplicates(subset=['_id'], keep='first')
    logger.info(f"Removed {initial_books - len(books_df)} duplicate books")
    
    # Ratings: Remove duplicate user-book pairs (keep last rating)
    initial_ratings = len(ratings_df)
    ratings_df = ratings_df.drop_duplicates(subset=['user_id', 'isbn'], keep='last')
    logger.info(f"Removed {initial_ratings - len(ratings_df)} duplicate ratings")
    
    return books_df, ratings_df


def handle_outliers(ratings_df: pd.DataFrame) -> pd.DataFrame:
    """Handle outliers in ratings"""
    logger.info("Handling outliers...")
    
    # Ratings should be 1-10 (0 means implicit/not rated)
    initial = len(ratings_df)
    
    # Keep only explicit ratings (1-10)
    ratings_df = ratings_df[ratings_df['rating'].between(1, 10)]
    
    logger.info(f"Removed {initial - len(ratings_df)} ratings outside 1-10 range")
    
    return ratings_df


def filter_active_users_and_books(
    ratings_df: pd.DataFrame,
    min_user_ratings: int = 5,
    min_book_ratings: int = 5
) -> pd.DataFrame:
    """
    Filter to keep only active users and popular books
    This helps improve recommendation quality
    """
    logger.info(f"Filtering users with >= {min_user_ratings} ratings and books with >= {min_book_ratings} ratings...")
    
    initial = len(ratings_df)
    
    # Filter users
    user_counts = ratings_df['user_id'].value_counts()
    active_users = user_counts[user_counts >= min_user_ratings].index
    ratings_df = ratings_df[ratings_df['user_id'].isin(active_users)]
    
    # Filter books
    book_counts = ratings_df['isbn'].value_counts()
    popular_books = book_counts[book_counts >= min_book_ratings].index
    ratings_df = ratings_df[ratings_df['isbn'].isin(popular_books)]
    
    logger.info(f"Filtered from {initial:,} to {len(ratings_df):,} ratings")
    logger.info(f"Active users: {len(ratings_df['user_id'].unique()):,}")
    logger.info(f"Popular books: {len(ratings_df['isbn'].unique()):,}")
    
    return ratings_df


def normalize_ratings_by_user(ratings_df: pd.DataFrame, return_params: bool = False):
    """
    Z-score normalize ratings per user
    Handles user bias (some users are generous raters, others are harsh)
    
    ⚡ PHASE 2 IMPROVEMENT: Fixes user rating bias
    Expected impact: Precision +5-10%, Better similarity matching
    
    Args:
        ratings_df: DataFrame with [user_id, isbn, rating]
        return_params: If True, also return (user_means, user_stds) for denormalization
    
    Returns:
        ratings_df with normalized ratings, or (ratings_df, user_means, user_stds)
    """
    logger.info("⚡ Normalizing ratings by user (Z-score)...")
    
    ratings_df = ratings_df.copy()
    
    # Calculate mean and std per user
    user_stats = ratings_df.groupby('user_id')['rating'].agg(['mean', 'std']).reset_index()
    user_stats.columns = ['user_id', 'user_mean', 'user_std']
    
    # Handle users with only 1 rating (std=0)
    user_stats['user_std'] = user_stats['user_std'].fillna(1.0)
    user_stats.loc[user_stats['user_std'] == 0, 'user_std'] = 1.0
    
    # Merge stats and normalize
    ratings_df = ratings_df.merge(user_stats, on='user_id', how='left')
    ratings_df['rating_normalized'] = (ratings_df['rating'] - ratings_df['user_mean']) / ratings_df['user_std']
    
    # Clip to [-3, 3] to handle outliers
    ratings_df['rating_normalized'] = np.clip(ratings_df['rating_normalized'], -3, 3)
    
    logger.info(f"✓ Normalized {len(ratings_df):,} ratings")
    logger.info(f"  Original rating range: [{ratings_df['rating'].min():.1f}, {ratings_df['rating'].max():.1f}]")
    logger.info(f"  Normalized rating range: [{ratings_df['rating_normalized'].min():.2f}, {ratings_df['rating_normalized'].max():.2f}]")
    
    # Keep original for reference
    ratings_df['rating_original'] = ratings_df['rating']
    ratings_df['rating'] = ratings_df['rating_normalized']
    
    if return_params:
        # Return normalization parameters for later denormalization
        norm_params = user_stats[['user_id', 'user_mean', 'user_std']].set_index('user_id')
        ratings_df = ratings_df.drop(columns=['user_mean', 'user_std', 'rating_normalized'])
        return ratings_df, norm_params
    else:
        ratings_df = ratings_df.drop(columns=['user_mean', 'user_std', 'rating_normalized'])
        return ratings_df


def denormalize_prediction(user_id: int, normalized_rating: float, norm_params: pd.DataFrame) -> float:
    """
    Convert normalized rating back to original scale
    
    Args:
        user_id: User ID
        normalized_rating: Predicted rating in Z-score scale
        norm_params: DataFrame with user_mean and user_std (indexed by user_id)
    
    Returns:
        Denormalized rating on original 1-10 scale
    """
    if user_id not in norm_params.index:
        # Unknown user - use global mean (fallback)
        return 5.0
    
    user_mean = norm_params.loc[user_id, 'user_mean']
    user_std = norm_params.loc[user_id, 'user_std']
    
    # Reverse Z-score: rating = normalized * std + mean
    denormalized = normalized_rating * user_std + user_mean
    
    # Clip to valid range
    return np.clip(denormalized, 1, 10)


def normalize_ratings(ratings_df: pd.DataFrame, return_params: bool = False):
    """
    Normalize ratings using z-score normalization per user
    ⚡ PHASE 2 IMPROVEMENT: Fixes user rating bias
    
    Some users rate generously (always 8-10), others are harsh (always 2-4)
    Z-score normalization centers each user's ratings around 0 with std=1
    This makes similarity calculations fairer
    
    Args:
        ratings_df: DataFrame with ratings
        return_params: If True, also return normalization parameters
    
    Returns:
        Normalized ratings_df, or (ratings_df, norm_params) if return_params=True
    """
    return normalize_ratings_by_user(ratings_df, return_params=return_params)


def get_clean_data(
    min_user_ratings: int = 5,
    min_book_ratings: int = 5,
    normalize: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Get cleaned and processed data ready for model training
    
    Args:
        min_user_ratings: Minimum ratings per user
        min_book_ratings: Minimum ratings per book
        normalize: Whether to normalize ratings
    
    Returns:
        Tuple of (books_df, ratings_df)
    """
    books_df, ratings_df = get_dataframes()
    
    # Clean data
    books_df, ratings_df = handle_missing_values(books_df, ratings_df)
    books_df, ratings_df = remove_duplicates(books_df, ratings_df)
    ratings_df = handle_outliers(ratings_df)
    
    # Filter active users and books
    ratings_df = filter_active_users_and_books(
        ratings_df,
        min_user_ratings=min_user_ratings,
        min_book_ratings=min_book_ratings
    )
    
    # Normalize if requested
    if normalize:
        ratings_df = normalize_ratings(ratings_df)
    
    # Filter books to only those with ratings
    books_with_ratings = ratings_df['isbn'].unique()
    books_df = books_df[books_df['_id'].isin(books_with_ratings)]
    
    logger.info(f"Final dataset: {len(books_df):,} books, {len(ratings_df):,} ratings")
    
    return books_df, ratings_df


def get_cleaning_stats() -> Dict[str, Any]:
    """Get statistics about data quality"""
    books_df, ratings_df = get_dataframes()
    
    return {
        "books": {
            "total": len(books_df),
            "missing_values": analyze_missing_values(books_df, "Books"),
        },
        "ratings": {
            "total": len(ratings_df),
            "unique_users": ratings_df['user_id'].nunique(),
            "unique_books": ratings_df['isbn'].nunique(),
            "rating_distribution": ratings_df['rating'].value_counts().to_dict(),
        }
    }


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky Book Recommendation - Data Cleaning")
    print("=" * 50)
    
    # Get cleaning stats
    stats = get_cleaning_stats()
    print(f"\nOriginal Data:")
    print(f"  Books: {stats['books']['total']:,}")
    print(f"  Ratings: {stats['ratings']['total']:,}")
    print(f"  Unique users: {stats['ratings']['unique_users']:,}")
    print(f"  Unique books: {stats['ratings']['unique_books']:,}")
    
    # Clean data
    print("\nCleaning data...")
    books_df, ratings_df = get_clean_data()
    
    print(f"\nCleaned Data:")
    print(f"  Books: {len(books_df):,}")
    print(f"  Ratings: {len(ratings_df):,}")
    print(f"  Unique users: {ratings_df['user_id'].nunique():,}")
    print(f"  Unique books: {ratings_df['isbn'].nunique():,}")
