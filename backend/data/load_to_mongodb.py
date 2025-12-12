"""
Load Dataset to MongoDB Module
Reads CSV files and loads them into MongoDB localhost
"""
import sys
from pathlib import Path
import pandas as pd
import logging
from typing import Dict, Any, List

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_db, BOOKS_COLLECTION, RATINGS_COLLECTION, USERS_COLLECTION
from data.download_dataset import get_books_file, get_ratings_file

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def clean_book_record(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean and transform a book record for MongoDB"""
    # Handle year - convert to int if possible
    year = row.get('Year-Of-Publication')
    try:
        year = int(year) if pd.notna(year) and str(year).isdigit() else None
    except:
        year = None
    
    return {
        "_id": str(row.get('ISBN', '')).strip(),
        "title": str(row.get('Book-Title', '')).strip(),
        "author": str(row.get('Book-Author', '')).strip(),
        "year": year,
        "publisher": str(row.get('Publisher', '')).strip() if pd.notna(row.get('Publisher')) else None,
        # CSV columns are: Image-URL-L (S), Image-URL-L.1 (M), Image-URL-L.2 (L)
        "image_url_s": row.get('Image-URL-L') if pd.notna(row.get('Image-URL-L')) else None,
        "image_url_m": row.get('Image-URL-L.1') if pd.notna(row.get('Image-URL-L.1')) else None,
        "image_url_l": row.get('Image-URL-L.2') if pd.notna(row.get('Image-URL-L.2')) else None,
    }


def clean_rating_record(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean and transform a rating record for MongoDB"""
    return {
        "user_id": int(row.get('User-ID', 0)),
        "isbn": str(row.get('ISBN', '')).strip(),
        "rating": int(row.get('Book-Rating', 0)),
    }


def load_books_to_mongodb(limit: int = None) -> int:
    """
    Load books from CSV to MongoDB
    
    Args:
        limit: Optional limit for testing (None = all books)
    
    Returns:
        Number of books loaded
    """
    logger.info("Loading books to MongoDB...")
    
    books_file = get_books_file()
    logger.info(f"Reading from: {books_file}")
    
    # Read CSV with proper encoding
    df = pd.read_csv(
        books_file,
        encoding='latin-1',  # Book dataset uses latin-1 encoding
        on_bad_lines='skip',
        low_memory=False
    )
    
    if limit:
        df = df.head(limit)
    
    logger.info(f"Read {len(df)} books from CSV")
    
    # Get database and collection
    db = get_db()
    collection = db[BOOKS_COLLECTION]
    
    # Drop existing collection
    collection.drop()
    logger.info("Dropped existing books collection")
    
    # Transform and insert
    books = []
    for _, row in df.iterrows():
        try:
            book = clean_book_record(row.to_dict())
            if book["_id"]:  # Only add if ISBN exists
                books.append(book)
        except Exception as e:
            logger.warning(f"Error processing book: {e}")
    
    if books:
        # Use insert_many with ordered=False to continue on duplicates
        try:
            result = collection.insert_many(books, ordered=False)
            inserted_count = len(result.inserted_ids)
        except Exception as e:
            # Count successful inserts
            inserted_count = collection.count_documents({})
            logger.warning(f"Some duplicates skipped: {e}")
    else:
        inserted_count = 0
    
    # Create indexes
    collection.create_index("title")
    collection.create_index("author")
    collection.create_index("year")
    collection.create_index("publisher")
    
    logger.info(f"Loaded {inserted_count} books to MongoDB")
    return inserted_count


def load_ratings_to_mongodb(limit: int = None) -> int:
    """
    Load ratings from CSV to MongoDB
    
    Args:
        limit: Optional limit for testing (None = all ratings)
    
    Returns:
        Number of ratings loaded
    """
    logger.info("Loading ratings to MongoDB...")
    
    ratings_file = get_ratings_file()
    logger.info(f"Reading from: {ratings_file}")
    
    # Read CSV
    df = pd.read_csv(ratings_file, encoding='latin-1', on_bad_lines='skip')
    
    if limit:
        df = df.head(limit)
    
    logger.info(f"Read {len(df)} ratings from CSV")
    
    # Get database and collection
    db = get_db()
    collection = db[RATINGS_COLLECTION]
    
    # Drop existing collection
    collection.drop()
    logger.info("Dropped existing ratings collection")
    
    # Transform and insert in batches
    batch_size = 10000
    total_inserted = 0
    
    ratings_batch = []
    for _, row in df.iterrows():
        try:
            rating = clean_rating_record(row.to_dict())
            if rating["isbn"] and rating["rating"] > 0:  # Only add explicit ratings
                ratings_batch.append(rating)
            
            if len(ratings_batch) >= batch_size:
                collection.insert_many(ratings_batch)
                total_inserted += len(ratings_batch)
                logger.info(f"Inserted {total_inserted} ratings...")
                ratings_batch = []
                
        except Exception as e:
            logger.warning(f"Error processing rating: {e}")
    
    # Insert remaining
    if ratings_batch:
        collection.insert_many(ratings_batch)
        total_inserted += len(ratings_batch)
    
    # Create indexes
    collection.create_index("user_id")
    collection.create_index("isbn")
    collection.create_index([("user_id", 1), ("isbn", 1)])
    
    logger.info(f"Loaded {total_inserted} ratings to MongoDB")
    return total_inserted


def create_users_collection() -> int:
    """
    Create users collection from ratings data
    Extracts unique users and their rated books
    
    Returns:
        Number of users created
    """
    logger.info("Creating users collection from ratings...")
    
    db = get_db()
    ratings_col = db[RATINGS_COLLECTION]
    users_col = db[USERS_COLLECTION]
    
    # Drop existing
    users_col.drop()
    
    # Aggregate users from ratings
    pipeline = [
        {
            "$group": {
                "_id": "$user_id",
                "rated_books": {"$addToSet": "$isbn"},
                "total_ratings": {"$sum": 1}
            }
        }
    ]
    
    users = list(ratings_col.aggregate(pipeline))
    
    if users:
        users_col.insert_many(users)
    
    # Create index
    users_col.create_index("total_ratings")
    
    logger.info(f"Created {len(users)} users in MongoDB")
    return len(users)


def load_all_to_mongodb(books_limit: int = None, ratings_limit: int = None) -> Dict[str, int]:
    """
    Load all data to MongoDB
    
    Args:
        books_limit: Limit books for testing
        ratings_limit: Limit ratings for testing
    
    Returns:
        Dictionary with counts of loaded items
    """
    results = {}
    
    results["books"] = load_books_to_mongodb(limit=books_limit)
    results["ratings"] = load_ratings_to_mongodb(limit=ratings_limit)
    results["users"] = create_users_collection()
    
    return results


def get_stats() -> Dict[str, Any]:
    """Get statistics about loaded data"""
    db = get_db()
    
    return {
        "books_count": db[BOOKS_COLLECTION].count_documents({}),
        "ratings_count": db[RATINGS_COLLECTION].count_documents({}),
        "users_count": db[USERS_COLLECTION].count_documents({}),
        "avg_ratings_per_user": db[RATINGS_COLLECTION].count_documents({}) / max(db[USERS_COLLECTION].count_documents({}), 1),
    }


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky Book Recommendation - Load to MongoDB")
    print("=" * 50)
    
    # Load with optional limits for testing
    # Set limits to None for full dataset
    results = load_all_to_mongodb(
        books_limit=None,  # Load all books
        ratings_limit=None  # Load all ratings
    )
    
    print(f"\nData loaded successfully!")
    print(f"  Books: {results['books']:,}")
    print(f"  Ratings: {results['ratings']:,}")
    print(f"  Users: {results['users']:,}")
    
    # Show stats
    stats = get_stats()
    print(f"\nDatabase Statistics:")
    print(f"  Total books: {stats['books_count']:,}")
    print(f"  Total ratings: {stats['ratings_count']:,}")
    print(f"  Total users: {stats['users_count']:,}")
    print(f"  Avg ratings/user: {stats['avg_ratings_per_user']:.2f}")
