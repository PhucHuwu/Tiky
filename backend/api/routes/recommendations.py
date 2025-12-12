"""
Recommendations API Routes
Endpoints for getting book recommendations
"""
import sys
from pathlib import Path
from fastapi import APIRouter, Query, HTTPException, Body
from typing import List, Optional
from pydantic import BaseModel

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from database.connection import get_db, BOOKS_COLLECTION, RATINGS_COLLECTION
from services.model_manager import model_manager

router = APIRouter()


class RatingRequest(BaseModel):
    user_id: int
    isbn: str
    rating: int


@router.get("/{user_id}")
async def get_recommendations(
    user_id: int,
    n: int = Query(10, ge=1, le=50, description="Number of recommendations"),
    model: str = Query("hybrid", description="Model to use: user_based_cf, item_based_cf, content_based, hybrid")
):
    """Get personalized recommendations for a user"""
    try:
        recommendations = model_manager.recommend(user_id, model_name=model, n=n)
        return {
            "user_id": user_id,
            "model": model,
            "recommendations": recommendations
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")


@router.get("/similar/{isbn}")
async def get_similar_books(
    isbn: str,
    n: int = Query(10, ge=1, le=50, description="Number of similar books"),
    model: str = Query("hybrid", description="Model to use: item_based_cf, content_based, hybrid")
):
    """Get books similar to a given book"""
    try:
        model_instance = model_manager.get_model(model)
        
        similar = []
        if model_instance and hasattr(model_instance, 'get_similar_items'):
            similar = model_instance.get_similar_items(isbn, n=n)
        
        db = get_db()
        result = []
        
        # Strategy 1: Use Model Recommendations
        if similar:
            for similar_isbn, score in similar:
                book = db[BOOKS_COLLECTION].find_one({"_id": similar_isbn})
                if book:
                    result.append({
                        "isbn": similar_isbn,
                        "title": book.get("title"),
                        "author": book.get("author"),
                        "image_url": book.get("image_url_l"),
                        "similarity_score": round(score, 4),
                        "source": "model"
                    })
        
        # Strategy 2: Fallback to Author/Publisher (if model returned nothing or very few)
        if len(result) < n:
            # Get current book details
            current_book = db[BOOKS_COLLECTION].find_one({"_id": isbn})
            
            if current_book:
                author = current_book.get("author")
                
                # Find books by same author
                if author:
                    # Exclude current book and already found similar books
                    exclude_isbns = [isbn] + [item['isbn'] for item in result]
                    
                    pipeline = [
                        {"$match": {
                            "author": author,
                            "_id": {"$nin": exclude_isbns}
                        }},
                        {"$sample": {"size": n - len(result)}},  # Random sample from same author
                        {"$project": {
                            "isbn": "$_id",
                            "title": 1,
                            "author": 1,
                            "image_url_l": 1
                        }}
                    ]
                    
                    fallback_books = list(db[BOOKS_COLLECTION].aggregate(pipeline))
                    
                    for book in fallback_books:
                        result.append({
                            "isbn": book["_id"],
                            "title": book.get("title"),
                            "author": book.get("author"),
                            "image_url": book.get("image_url_l"),
                            "similarity_score": 0.0, # Indication of fallback
                            "source": "author_fallback"
                        })

        return {
            "source_isbn": isbn,
            "model": model,
            "similar_books": result[:n]  # Ensure we don't exceed n
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Log error but try to return something useful if possible, or raise
        print(f"Error in similar books: {e}") 
        raise HTTPException(status_code=500, detail=f"Failed to get similar items: {str(e)}")


@router.post("/rate")
async def rate_book(rating_request: RatingRequest):
    """Submit a rating for a book"""
    db = get_db()
    
    # Validate book exists
    book = db[BOOKS_COLLECTION].find_one({"_id": rating_request.isbn})
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Validate rating
    if not 1 <= rating_request.rating <= 10:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 10")
    
    # Insert or update rating
    db[RATINGS_COLLECTION].update_one(
        {"user_id": rating_request.user_id, "isbn": rating_request.isbn},
        {"$set": {"rating": rating_request.rating}},
        upsert=True
    )
    
    return {
        "success": True,
        "user_id": rating_request.user_id,
        "isbn": rating_request.isbn,
        "rating": rating_request.rating
    }


@router.get("/{user_id}/rating/{isbn}")
async def get_user_book_rating(user_id: int, isbn: str):
    """Get a user's rating for a specific book"""
    db = get_db()
    
    rating_doc = db[RATINGS_COLLECTION].find_one({
        "user_id": user_id,
        "isbn": isbn
    })
    
    if rating_doc:
        return {
            "user_id": user_id,
            "isbn": isbn,
            "rating": rating_doc.get("rating")
        }
    else:
        return {
            "user_id": user_id,
            "isbn": isbn,
            "rating": None
        }


@router.get("/user/{user_id}/history")
async def get_user_ratings(
    user_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):
    """Get a user's rating history"""
    db = get_db()
    
    # Use aggregation to join with books and filter valid ones
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$lookup": {
            "from": BOOKS_COLLECTION,
            "localField": "isbn", 
            "foreignField": "_id",
            "as": "book_info"
        }},
        {"$unwind": "$book_info"},  # This filters out ratings where book is not found
        {
            "$facet": {
                "metadata": [{"$count": "total"}],
                "data": [
                    {"$skip": (page - 1) * page_size},
                    {"$limit": page_size},
                    {"$project": {
                        "_id": 0,
                        "isbn": 1,
                        "user_rating": "$rating",
                        "title": "$book_info.title",
                        "author": "$book_info.author",
                        "image_url": "$book_info.image_url_l"
                    }}
                ]
            }
        }
    ]
    
    try:
        result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
        
        if not result or not result[0]["metadata"]:
            total = 0
            items = []
        else:
            total = result[0]["metadata"][0]["total"]
            items = result[0]["data"]
            
        return {
            "user_id": user_id,
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size if page_size > 0 else 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")
