"""
Pydantic Models for MongoDB Documents
Defines schemas for Books, Ratings, Users, and Model metadata
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class Book(BaseModel):
    """Book document schema"""
    isbn: str = Field(..., alias="_id", description="ISBN as document ID")
    title: str = Field(..., description="Book title")
    author: str = Field(..., description="Book author")
    year: Optional[int] = Field(None, description="Year of publication")
    publisher: Optional[str] = Field(None, description="Publisher name")
    image_url_s: Optional[str] = Field(None, description="Small image URL")
    image_url_m: Optional[str] = Field(None, description="Medium image URL")
    image_url_l: Optional[str] = Field(None, description="Large image URL")
    
    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "_id": "0195153448",
                "title": "Classical Mythology",
                "author": "Mark P. O. Morford",
                "year": 2002,
                "publisher": "Oxford University Press",
                "image_url_m": "http://images.amazon.com/images/P/0195153448.01.MZZZZZZZ.jpg"
            }
        }


class Rating(BaseModel):
    """Rating document schema"""
    user_id: int = Field(..., description="User ID")
    isbn: str = Field(..., description="Book ISBN")
    rating: int = Field(..., ge=0, le=10, description="Rating value (0-10)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": 276725,
                "isbn": "0195153448",
                "rating": 8
            }
        }


class User(BaseModel):
    """User document schema"""
    user_id: int = Field(..., alias="_id", description="User ID")
    rated_books: List[str] = Field(default_factory=list, description="List of rated ISBNs")
    total_ratings: int = Field(default=0, description="Total number of ratings")
    
    class Config:
        populate_by_name = True


class ModelStatus(str, Enum):
    """Model training status enum"""
    NOT_TRAINED = "not_trained"
    TRAINING = "training"
    TRAINED = "trained"
    FAILED = "failed"


class ModelMetrics(BaseModel):
    """Model evaluation metrics"""
    rmse: Optional[float] = Field(None, description="Root Mean Square Error")
    mae: Optional[float] = Field(None, description="Mean Absolute Error")
    precision_at_k: Optional[float] = Field(None, description="Precision@K")
    recall_at_k: Optional[float] = Field(None, description="Recall@K")
    k_value: int = Field(default=10, description="K value used for Precision/Recall")


class ModelInfo(BaseModel):
    """Model metadata schema"""
    name: str = Field(..., description="Model name")
    display_name: str = Field(..., description="Human readable name")
    status: ModelStatus = Field(default=ModelStatus.NOT_TRAINED)
    metrics: Optional[ModelMetrics] = Field(None, description="Evaluation metrics")
    last_trained: Optional[datetime] = Field(None, description="Last training timestamp")
    training_duration_seconds: Optional[float] = Field(None, description="Training duration")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "user_based_cf",
                "display_name": "User-Based Collaborative Filtering",
                "status": "trained",
                "metrics": {
                    "rmse": 1.23,
                    "mae": 0.98,
                    "precision_at_k": 0.15,
                    "recall_at_k": 0.08
                },
                "last_trained": "2024-01-15T10:30:00Z"
            }
        }


class TrainingHistory(BaseModel):
    """Training history record"""
    model_name: str = Field(..., description="Model name")
    started_at: datetime = Field(..., description="Training start time")
    completed_at: Optional[datetime] = Field(None, description="Training completion time")
    status: ModelStatus = Field(..., description="Training status")
    metrics: Optional[ModelMetrics] = Field(None, description="Evaluation metrics")
    error_message: Optional[str] = Field(None, description="Error message if failed")


# Response models for API
class BookResponse(BaseModel):
    """Book response with additional computed fields"""
    isbn: str
    title: str
    author: str
    year: Optional[int] = None
    publisher: Optional[str] = None
    image_url: Optional[str] = None
    average_rating: Optional[float] = None
    rating_count: Optional[int] = None


class RecommendationResponse(BaseModel):
    """Recommendation response"""
    isbn: str
    title: str
    author: str
    image_url: Optional[str] = None
    predicted_rating: Optional[float] = None
    similarity_score: Optional[float] = None


class PaginatedResponse(BaseModel):
    """Generic paginated response"""
    items: List
    total: int
    page: int
    page_size: int
    total_pages: int
