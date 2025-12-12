"""
Data Analysis Module
Provides analysis and visualization functions for the book dataset
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Dict, Any, List
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_db, BOOKS_COLLECTION, RATINGS_COLLECTION, USERS_COLLECTION

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_rating_distribution() -> Dict[str, Any]:
    """
    Get the distribution of ratings
    Returns data suitable for histogram visualization
    """
    db = get_db()
    
    pipeline = [
        {"$match": {"rating": {"$gte": 1, "$lte": 10}}},
        {"$group": {"_id": "$rating", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    
    distribution = {
        "labels": [item["_id"] for item in result],
        "values": [item["count"] for item in result],
        "total": sum(item["count"] for item in result)
    }
    
    # Calculate statistics
    all_ratings = []
    for item in result:
        all_ratings.extend([item["_id"]] * item["count"])
    
    if all_ratings:
        distribution["mean"] = round(np.mean(all_ratings), 2)
        distribution["median"] = float(np.median(all_ratings))
        distribution["std"] = round(np.std(all_ratings), 2)
    
    return distribution


def get_top_books(limit: int = 10, min_ratings: int = 50) -> List[Dict[str, Any]]:
    """
    Get top rated books with minimum number of ratings
    
    Args:
        limit: Number of books to return
        min_ratings: Minimum ratings required
    """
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
    
    return list(db[RATINGS_COLLECTION].aggregate(pipeline))


def get_top_publishers(limit: int = 10) -> List[Dict[str, Any]]:
    """Get publishers with most books"""
    db = get_db()
    
    pipeline = [
        {"$match": {"publisher": {"$ne": None, "$ne": ""}}},
        {"$group": {"_id": "$publisher", "book_count": {"$sum": 1}}},
        {"$sort": {"book_count": -1}},
        {"$limit": limit},
        {"$project": {
            "publisher": "$_id",
            "book_count": 1,
            "_id": 0
        }}
    ]
    
    return list(db[BOOKS_COLLECTION].aggregate(pipeline))


def get_yearly_stats() -> Dict[str, Any]:
    """Get book publication statistics by year"""
    db = get_db()
    
    pipeline = [
        {"$match": {"year": {"$gte": 1900, "$lte": 2024}}},
        {"$group": {"_id": "$year", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    
    result = list(db[BOOKS_COLLECTION].aggregate(pipeline))
    
    return {
        "years": [item["_id"] for item in result],
        "counts": [item["count"] for item in result],
        "total_books": sum(item["count"] for item in result)
    }


def get_author_stats(limit: int = 10) -> List[Dict[str, Any]]:
    """Get most prolific authors"""
    db = get_db()
    
    pipeline = [
        {"$match": {"author": {"$ne": None, "$ne": "", "$ne": "Unknown Author"}}},
        {"$group": {"_id": "$author", "book_count": {"$sum": 1}}},
        {"$sort": {"book_count": -1}},
        {"$limit": limit},
        {"$project": {
            "author": "$_id",
            "book_count": 1,
            "_id": 0
        }}
    ]
    
    return list(db[BOOKS_COLLECTION].aggregate(pipeline))


def get_user_activity_stats() -> Dict[str, Any]:
    """Get user activity statistics"""
    db = get_db()
    
    # Rating counts per user
    pipeline = [
        {"$group": {"_id": "$user_id", "rating_count": {"$sum": 1}}},
        {"$group": {
            "_id": None,
            "avg_ratings": {"$avg": "$rating_count"},
            "max_ratings": {"$max": "$rating_count"},
            "min_ratings": {"$min": "$rating_count"},
            "total_users": {"$sum": 1}
        }}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    
    if result:
        stats = result[0]
        return {
            "total_users": stats["total_users"],
            "avg_ratings_per_user": round(stats["avg_ratings"], 2),
            "max_ratings_by_user": stats["max_ratings"],
            "min_ratings_by_user": stats["min_ratings"]
        }
    
    return {}


def get_book_popularity_stats() -> Dict[str, Any]:
    """Get book popularity statistics"""
    db = get_db()
    
    # Rating counts per book
    pipeline = [
        {"$group": {"_id": "$isbn", "rating_count": {"$sum": 1}}},
        {"$group": {
            "_id": None,
            "avg_ratings": {"$avg": "$rating_count"},
            "max_ratings": {"$max": "$rating_count"},
            "min_ratings": {"$min": "$rating_count"},
            "total_books": {"$sum": 1}
        }}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    
    if result:
        stats = result[0]
        return {
            "total_rated_books": stats["total_books"],
            "avg_ratings_per_book": round(stats["avg_ratings"], 2),
            "max_ratings_for_book": stats["max_ratings"],
            "min_ratings_for_book": stats["min_ratings"]
        }
    
    return {}


def get_dataset_summary() -> Dict[str, Any]:
    """Get comprehensive dataset summary"""
    db = get_db()
    
    return {
        "books": {
            "total": db[BOOKS_COLLECTION].count_documents({}),
            "with_year": db[BOOKS_COLLECTION].count_documents({"year": {"$exists": True, "$ne": None}}),
            "with_publisher": db[BOOKS_COLLECTION].count_documents({"publisher": {"$exists": True, "$ne": None}}),
        },
        "ratings": {
            "total": db[RATINGS_COLLECTION].count_documents({}),
            "explicit": db[RATINGS_COLLECTION].count_documents({"rating": {"$gte": 1}}),
        },
        "users": {
            "total": db[USERS_COLLECTION].count_documents({})
        },
        "rating_distribution": get_rating_distribution(),
        "user_activity": get_user_activity_stats(),
        "book_popularity": get_book_popularity_stats()
    }


def get_rating_by_year_heatmap() -> Dict[str, Any]:
    """Get rating distribution by publication year for heatmap"""
    db = get_db()
    
    pipeline = [
        {"$lookup": {
            "from": BOOKS_COLLECTION,
            "localField": "isbn",
            "foreignField": "_id",
            "as": "book"
        }},
        {"$unwind": "$book"},
        {"$match": {"book.year": {"$gte": 1990, "$lte": 2024}}},
        {"$group": {
            "_id": {"year": "$book.year", "rating": "$rating"},
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id.year": 1, "_id.rating": 1}}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    
    # Transform to heatmap format
    heatmap_data = []
    for item in result:
        heatmap_data.append({
            "year": item["_id"]["year"],
            "rating": item["_id"]["rating"],
            "count": item["count"]
        })
    
    return {"data": heatmap_data}


def get_user_activity_heatmap() -> Dict[str, Any]:
    """Get user activity distribution by rating count ranges"""
    db = get_db()
    
    # Group users by their rating counts
    pipeline = [
        {"$group": {
            "_id": "$user_id",
            "rating_count": {"$sum": 1},
            "avg_rating": {"$avg": "$rating"}
        }},
        {"$project": {
            "rating_count": 1,
            "avg_rating": {"$round": ["$avg_rating", 0]},
            "activity_level": {
                "$switch": {
                    "branches": [
                        {"case": {"$lte": ["$rating_count", 5]}, "then": "1-5"},
                        {"case": {"$lte": ["$rating_count", 10]}, "then": "6-10"},
                        {"case": {"$lte": ["$rating_count", 20]}, "then": "11-20"},
                        {"case": {"$lte": ["$rating_count", 50]}, "then": "21-50"},
                    ],
                    "default": "50+"
                }
            }
        }},
        {"$group": {
            "_id": {"activity_level": "$activity_level", "avg_rating": "$avg_rating"},
            "user_count": {"$sum": 1}
        }},
        {"$sort": {"_id.avg_rating": 1}}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    
    heatmap_data = []
    for item in result:
        if item["_id"]["avg_rating"] is not None:
            heatmap_data.append({
                "activity_level": item["_id"]["activity_level"],
                "avg_rating": int(item["_id"]["avg_rating"]),
                "user_count": item["user_count"]
            })
    
    return {"data": heatmap_data}


def get_analytics_for_charts() -> Dict[str, Any]:
    """Get all analytics data formatted for frontend charts"""
    return {
        "rating_distribution": get_rating_distribution(),
        "top_books": get_top_books(limit=10),
        "top_publishers": get_top_publishers(limit=10),
        "top_authors": get_author_stats(limit=10),
        "yearly_stats": get_yearly_stats(),
        "rating_by_year_heatmap": get_rating_by_year_heatmap(),
        "user_activity_heatmap": get_user_activity_heatmap(),
        "summary": get_dataset_summary()
    }


if __name__ == "__main__":
    print("=" * 50)
    print("Tiky Book Recommendation - Data Analysis")
    print("=" * 50)
    
    summary = get_dataset_summary()
    
    print(f"\nDataset Summary:")
    print(f"  Books: {summary['books']['total']:,}")
    print(f"  Ratings: {summary['ratings']['total']:,}")
    print(f"  Users: {summary['users']['total']:,}")
    
    print(f"\nRating Distribution:")
    dist = summary['rating_distribution']
    if 'mean' in dist:
        print(f"  Mean: {dist['mean']}")
        print(f"  Median: {dist['median']}")
        print(f"  Std: {dist['std']}")
    
    print(f"\nTop 5 Rated Books:")
    for i, book in enumerate(get_top_books(limit=5), 1):
        print(f"  {i}. {book['title'][:40]}... - {book['avg_rating']} ({book['rating_count']} ratings)")
    
    print(f"\nTop 5 Publishers:")
    for i, pub in enumerate(get_top_publishers(limit=5), 1):
        print(f"  {i}. {pub['publisher'][:30]}... - {pub['book_count']} books")
