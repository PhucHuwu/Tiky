"""
Content-Based Filtering Model
Recommends items based on item features (title, author, publisher)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import Dict, List, Tuple, Optional
import pickle
import logging
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import MODEL_SAVE_DIR
from database.connection import get_db, BOOKS_COLLECTION

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentBasedFiltering:
    """
    Content-Based Filtering using TF-IDF
    Recommends books based on their textual features
    """
    
    def __init__(self, max_features: int = 5000):
        self.max_features = max_features
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None
        self.item_similarity = None
        self.isbn_to_idx = {}
        self.idx_to_isbn = {}
        self.books_df = None
        self.is_trained = False
        
    def _create_content_features(self, books_df: pd.DataFrame) -> pd.Series:
        """Create combined text features for each book"""
        features = []
        
        for _, row in books_df.iterrows():
            # Combine title, author, and publisher
            parts = []
            
            if pd.notna(row.get('title')):
                parts.append(str(row['title']))
            
            if pd.notna(row.get('author')):
                # Repeat author for more weight
                parts.append(str(row['author']) * 2)
            
            if pd.notna(row.get('publisher')):
                parts.append(str(row['publisher']))
            
            if pd.notna(row.get('year')):
                # Add decade for temporal features
                try:
                    decade = (int(row['year']) // 10) * 10
                    parts.append(f"decade_{decade}")
                except:
                    pass
            
            features.append(' '.join(parts))
        
        return pd.Series(features)
    
    def fit(self, books_df: pd.DataFrame = None) -> 'ContentBasedFiltering':
        """
        Train the model on book features
        
        Args:
            books_df: DataFrame with book features. If None, loads from MongoDB
        """
        logger.info("Training Content-Based model...")
        start_time = datetime.now()
        
        # Load books if not provided
        if books_df is None:
            db = get_db()
            books_df = pd.DataFrame(list(db[BOOKS_COLLECTION].find()))
        
        self.books_df = books_df.copy()
        
        # Create mappings
        self.isbn_to_idx = {isbn: idx for idx, isbn in enumerate(books_df['_id'])}
        self.idx_to_isbn = {idx: isbn for isbn, idx in self.isbn_to_idx.items()}
        
        logger.info(f"Processing {len(books_df)} books...")
        
        # Create content features
        content_features = self._create_content_features(books_df)
        
        # TF-IDF vectorization
        logger.info("Computing TF-IDF vectors...")
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.95,
            dtype=np.float32  # Optimize memory usage
        )
        
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(content_features)
        
        logger.info(f"TF-IDF matrix shape: {self.tfidf_matrix.shape}")
        
        # Compute similarity matrix (in batches for memory efficiency)
        logger.info("Computing similarity matrix...")
        # Output is dense n_items x n_items, but float32 keeps it manageable (~480MB for 11k items)
        self.item_similarity = cosine_similarity(self.tfidf_matrix, dense_output=True).astype(np.float32)
        
        self.is_trained = True
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"Content-Based model trained in {duration:.2f}s")
        
        return self
    
    def get_similar_items(self, item_id: str, n: int = 10) -> List[Tuple[str, float]]:
        """
        Get items similar to a given item based on content
        
        Returns:
            List of (isbn, similarity_score) tuples
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if item_id not in self.isbn_to_idx:
            logger.warning(f"Item {item_id} not found in model")
            return []
        
        item_idx = self.isbn_to_idx[item_id]
        similarities = self.item_similarity[item_idx]
        
        # Get top n+1 (excluding self)
        top_indices = np.argsort(similarities)[::-1][1:n+1]
        
        results = []
        for idx in top_indices:
            isbn = self.idx_to_isbn[idx]
            score = float(similarities[idx])
            results.append((isbn, score))
        
        return results
    
    def get_similar_items_with_details(self, item_id: str, n: int = 10) -> List[Dict]:
        """Get similar items with full book details"""
        similar = self.get_similar_items(item_id, n)
        
        results = []
        for isbn, score in similar:
            book_row = self.books_df[self.books_df['_id'] == isbn]
            if not book_row.empty:
                book = book_row.iloc[0].to_dict()
                book['similarity_score'] = score
                results.append(book)
        
        return results
    
    def recommend_for_user(
        self,
        liked_items: List[str],
        n: int = 10,
        exclude_items: List[str] = None
    ) -> List[Tuple[str, float]]:
        """
        Recommend items based on items the user has liked
        
        Args:
            liked_items: List of ISBNs the user has liked
            n: Number of recommendations
            exclude_items: Items to exclude (already rated)
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        if not liked_items:
            return []
        
        exclude_set = set(exclude_items) if exclude_items else set()
        exclude_set.update(liked_items)
        
        # Aggregate similarities from all liked items
        aggregated_scores = np.zeros(len(self.isbn_to_idx))
        
        for item_id in liked_items:
            if item_id in self.isbn_to_idx:
                item_idx = self.isbn_to_idx[item_id]
                aggregated_scores += self.item_similarity[item_idx]
        
        # Normalize
        aggregated_scores /= len(liked_items)
        
        # Sort and filter
        recommendations = []
        sorted_indices = np.argsort(aggregated_scores)[::-1]
        
        for idx in sorted_indices:
            isbn = self.idx_to_isbn[idx]
            if isbn not in exclude_set:
                recommendations.append((isbn, float(aggregated_scores[idx])))
                if len(recommendations) >= n:
                    break
        
        return recommendations
    
    def search_by_content(self, query: str, n: int = 10) -> List[Tuple[str, float]]:
        """
        Search for books using content similarity to a query string
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
            
        # Transform query to vector
        query_vec = self.tfidf_vectorizer.transform([query])
        
        # Calculate similarity
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        
        # Get top n results
        top_indices = np.argsort(similarities)[-n:][::-1]
        
        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score > 0:  # Only return relevant results
                isbn = self.idx_to_isbn[idx]
                results.append((isbn, score))
                
        return results
    
    def save(self, filepath: str = None):
        """Save model to disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "content_based.pkl"
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
        
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str = None) -> 'ContentBasedFiltering':
        """Load model from disk"""
        if filepath is None:
            filepath = MODEL_SAVE_DIR / "content_based.pkl"
        
        with open(filepath, 'rb') as f:
            model = pickle.load(f)
        
        logger.info(f"Model loaded from {filepath}")
        return model


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky - Content-Based Filtering Model")
    print("=" * 50)
    
    # Train model
    print("\nTraining Content-Based model...")
    model = ContentBasedFiltering(max_features=5000)
    model.fit()
    model.save()
    
    # Get a sample book
    sample_isbn = model.idx_to_isbn[0]
    sample_book = model.books_df[model.books_df['_id'] == sample_isbn].iloc[0]
    
    print(f"\nSample book: {sample_book['title']}")
    print(f"Author: {sample_book['author']}")
    
    # Get similar books
    similar = model.get_similar_items_with_details(sample_isbn, n=5)
    print(f"\nTop 5 similar books:")
    for book in similar:
        print(f"  - {book['title'][:50]}... (score: {book['similarity_score']:.3f})")
