"""
Analytics API Routes
Endpoints for data visualization and statistics
With in-memory caching to improve performance
"""
import sys
import time
from pathlib import Path
from fastapi import APIRouter, Query
from typing import Optional, Dict, Any

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from data.data_analysis import (
    get_rating_distribution,
    get_top_books,
    get_top_publishers,
    get_yearly_stats,
    get_author_stats,
    get_dataset_summary,
    get_analytics_for_charts
)

router = APIRouter()

# Simple in-memory cache
_cache: Dict[str, Any] = {}
_cache_time: Dict[str, float] = {}
CACHE_TTL = 300  # 5 minutes cache


def get_cached(key: str, fetch_func, *args, **kwargs):
    """Get from cache or fetch and cache"""
    now = time.time()
    if key in _cache and (now - _cache_time.get(key, 0)) < CACHE_TTL:
        return _cache[key]
    
    # Fetch fresh data
    data = fetch_func(*args, **kwargs)
    _cache[key] = data
    _cache_time[key] = now
    return data


@router.get("/summary")
async def get_summary():
    """Get comprehensive dataset summary (cached)"""
    return get_cached("summary", get_dataset_summary)


@router.get("/rating-distribution")
async def rating_distribution():
    """Get rating distribution for histogram (cached)"""
    return get_cached("rating_distribution", get_rating_distribution)


@router.get("/top-books")
async def top_books(
    limit: int = Query(10, ge=1, le=50),
    min_ratings: int = Query(50, ge=1)
):
    """Get top rated books (cached)"""
    cache_key = f"top_books_{limit}_{min_ratings}"
    return get_cached(cache_key, get_top_books, limit=limit, min_ratings=min_ratings)


@router.get("/top-publishers")
async def top_publishers(limit: int = Query(10, ge=1, le=50)):
    """Get publishers with most books (cached)"""
    cache_key = f"top_publishers_{limit}"
    return get_cached(cache_key, get_top_publishers, limit=limit)


@router.get("/top-authors")
async def top_authors(limit: int = Query(10, ge=1, le=50)):
    """Get most prolific authors (cached)"""
    cache_key = f"top_authors_{limit}"
    return get_cached(cache_key, get_author_stats, limit=limit)


@router.get("/yearly-stats")
async def yearly_stats():
    """Get book publication statistics by year (cached)"""
    return get_cached("yearly_stats", get_yearly_stats)


@router.get("/top-users")
async def get_top_users(limit: int = Query(20, ge=1, le=100)):
    """Get users ranked by number of ratings"""
    from database.connection import get_db, RATINGS_COLLECTION
    
    db = get_db()
    pipeline = [
        {"$group": {
            "_id": "$user_id",
            "rating_count": {"$sum": 1},
            "avg_rating": {"$avg": "$rating"}
        }},
        {"$sort": {"rating_count": -1}},
        {"$limit": limit},
        {"$project": {
            "user_id": "$_id",
            "rating_count": 1,
            "avg_rating": {"$round": ["$avg_rating", 2]},
            "_id": 0
        }}
    ]
    
    result = list(db[RATINGS_COLLECTION].aggregate(pipeline))
    return result


@router.get("/charts")
async def get_all_charts_data():
    """Get all analytics data for frontend charts (cached for 5 minutes)"""
    return get_cached("charts", get_analytics_for_charts)


@router.post("/cache/clear")
async def clear_cache():
    """Clear analytics cache (admin endpoint)"""
    global _cache, _cache_time
    _cache = {}
    _cache_time = {}
    return {"message": "Cache cleared", "status": "ok"}
