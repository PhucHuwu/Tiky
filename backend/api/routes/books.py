"""
Books API Routes
Endpoints for book-related operations
"""
import sys
from pathlib import Path
from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from database.connection import get_db, BOOKS_COLLECTION, RATINGS_COLLECTION
from services.model_manager import model_manager

router = APIRouter()


@router.get("")
async def get_books(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by title or author")
):
    """Get paginated list of books"""
    db = get_db()
    collection = db[BOOKS_COLLECTION]
    
    # Build query
    query = {}
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"author": {"$regex": search, "$options": "i"}}
        ]
    
    # Count total
    total = collection.count_documents(query)
    
    # Get books
    skip = (page - 1) * page_size
    cursor = collection.find(query).skip(skip).limit(page_size)
    
    books = []
    for book in cursor:
        books.append({
            "isbn": book["_id"],
            "title": book.get("title"),
            "author": book.get("author"),
            "year": book.get("year"),
            "publisher": book.get("publisher"),
            "image_url": book.get("image_url_l")
        })
    
    return {
        "items": books,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }


@router.get("/top")
async def get_top_books(
    limit: int = Query(10, ge=1, le=50, description="Number of books to return"),
    min_ratings: int = Query(50, ge=1, description="Minimum number of ratings")
):
    """Get top rated books"""
    db = get_db()
    
    pipeline = [
        {"$group": {
            "_id": "$isbn",
            "avg_rating": {"$avg": "$rating"},
            "rating_count": {"$sum": 1}
        }},
        {"$match": {"rating_count": {"$gte": min_ratings}}},
        {"$sort": {"avg_rating": -1, "rating_count": -1}},
        {"$limit": limit},
        {"$lookup": {
            "from": BOOKS_COLLECTION,
            "localField": "_id",
            "foreignField": "_id",
            "as": "book"
        }},
        {"$unwind": "$book"},
        {"$project": {
            "isbn": "$_id",
            "title": "$book.title",
            "author": "$book.author",
            "avg_rating": {"$round": ["$avg_rating", 2]},
            "rating_count": 1,
            "image_url": "$book.image_url_l"
        }}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    return result


@router.get("/search")
async def search_books(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=100)
):
    """Search books by title, author, or ISBN"""
    db = get_db()
    collection = db[BOOKS_COLLECTION]
    
    # 1. Exact/Regex Match (Keyword Search)
    query = {
        "$or": [
            {"title": {"$regex": q, "$options": "i"}},
            {"author": {"$regex": q, "$options": "i"}},
            {"_id": {"$regex": q, "$options": "i"}}
        ]
    }
    
    cursor = collection.find(query).limit(limit)
    
    books = []
    found_isbns = set()
    
    for book in cursor:
        books.append({
            "isbn": book["_id"],
            "title": book.get("title"),
            "author": book.get("author"),
            "image_url": book.get("image_url_l"),
            "source": "keyword"
        })
        found_isbns.add(book["_id"])
    
    # 2. Semantic/Content-Based Search (Recommendations)
    # Only if we haven't filled the limit yet, or to provide variety
    if len(books) < limit * 2:
        try:
            semantic_results = model_manager.search_books(q, n=limit)
            
            for res in semantic_results:
                if res['isbn'] not in found_isbns:
                    books.append({
                        "isbn": res['isbn'],
                        "title": res['title'],
                        "author": res['author'],
                        "image_url": res['image_url'],
                        "source": "semantic",
                        "similarity": res['similarity_score']
                    })
                    found_isbns.add(res['isbn'])
                    
                    if len(books) >= limit * 2: # Allow more results combined
                        break
        except Exception as e:
            # Ignore semantic search errors
            print(f"Semantic search failed: {e}")
            pass
    
    return books


@router.get("/{isbn}")
async def get_book(isbn: str):
    """Get a specific book by ISBN"""
    db = get_db()
    
    book = db[BOOKS_COLLECTION].find_one({"_id": isbn})
    
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Get rating stats
    rating_stats = list(db[RATINGS_COLLECTION].aggregate([
        {"$match": {"isbn": isbn}},
        {"$group": {
            "_id": None,
            "avg_rating": {"$avg": "$rating"},
            "rating_count": {"$sum": 1}
        }}
    ]))
    
    result = {
        "isbn": book["_id"],
        "title": book.get("title"),
        "author": book.get("author"),
        "year": book.get("year"),
        "publisher": book.get("publisher"),
        "image_url_s": book.get("image_url_s"),
        "image_url_m": book.get("image_url_m"),
        "image_url_l": book.get("image_url_l"),
        "average_rating": round(rating_stats[0]["avg_rating"], 2) if rating_stats else None,
        "rating_count": rating_stats[0]["rating_count"] if rating_stats else 0
    }
    
    return result
