"""
Admin API Routes
Endpoints for model management (retrain, evaluation, status)
Public access - no authentication required
"""
import sys
from pathlib import Path
from fastapi import APIRouter, Query, HTTPException, BackgroundTasks
from typing import Optional
from pydantic import BaseModel

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from services.model_manager import model_manager, MODEL_REGISTRY

router = APIRouter()


class RetrainRequest(BaseModel):
    min_user_ratings: int = 5
    min_book_ratings: int = 5
    test_size: float = 0.2
    k: int = 10


@router.get("/models")
async def get_all_models():
    """Get list of all models and their status"""
    return model_manager.get_all_models_info()


@router.get("/models/{model_name}")
async def get_model_info(model_name: str):
    """Get information about a specific model"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    models = model_manager.get_all_models_info()
    for model in models:
        if model['name'] == model_name:
            return model
    
    raise HTTPException(status_code=404, detail=f"Model {model_name} not found")


@router.get("/models/{model_name}/status")
async def get_model_status(model_name: str):
    """Get current status of a model"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    status = model_manager.get_model_status(model_name)
    is_loaded = model_manager.get_model(model_name) is not None
    
    return {
        "name": model_name,
        "status": status.value,
        "is_loaded": is_loaded
    }


@router.get("/models/{model_name}/evaluation")
async def get_model_evaluation(model_name: str):
    """Get evaluation metrics for a model"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    evaluation = model_manager.get_model_evaluation(model_name)
    
    if not evaluation:
        raise HTTPException(status_code=404, detail=f"No evaluation data for model {model_name}")
    
    return evaluation


@router.post("/models/{model_name}/retrain")
async def retrain_model(
    model_name: str,
    background_tasks: BackgroundTasks,
    request: RetrainRequest = None
):
    """Trigger retraining of a model"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    # Check if already training
    current_status = model_manager.get_model_status(model_name)
    if current_status.value == "training":
        raise HTTPException(status_code=409, detail=f"Model {model_name} is already training")
    
    # Use default parameters if not provided
    params = {
        "min_user_ratings": request.min_user_ratings if request else 5,
        "min_book_ratings": request.min_book_ratings if request else 5,
        "test_size": request.test_size if request else 0.2,
        "k": request.k if request else 10
    }
    
    # Start training in background
    def train_sync():
        model_manager.train_model(model_name, **params)
    
    background_tasks.add_task(train_sync)
    
    return {
        "success": True,
        "message": f"Training started for model {model_name}",
        "model_name": model_name,
        "parameters": params
    }


@router.post("/models/{model_name}/retrain-sync")
async def retrain_model_sync(
    model_name: str,
    request: RetrainRequest = None
):
    """Trigger retraining of a model synchronously (waits for completion)"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    # Check if already training
    current_status = model_manager.get_model_status(model_name)
    if current_status.value == "training":
        raise HTTPException(status_code=409, detail=f"Model {model_name} is already training")
    
    params = {
        "min_user_ratings": request.min_user_ratings if request else 5,
        "min_book_ratings": request.min_book_ratings if request else 5,
        "test_size": request.test_size if request else 0.2,
        "k": request.k if request else 10
    }
    
    result = model_manager.train_model(model_name, **params)
    
    return result


@router.get("/training-history")
async def get_training_history(
    model_name: Optional[str] = Query(None, description="Filter by model name"),
    limit: int = Query(10, ge=1, le=100)
):
    """Get training history"""
    return model_manager.get_training_history(model_name=model_name, limit=limit)


@router.post("/train-all")
async def train_all_models(background_tasks: BackgroundTasks):
    """Train all models"""
    models_to_train = list(MODEL_REGISTRY.keys())
    
    def train_all_sync():
        for model_name in models_to_train:
            try:
                model_manager.train_model(model_name)
            except Exception as e:
                print(f"Failed to train {model_name}: {e}")
    
    background_tasks.add_task(train_all_sync)
    
    return {
        "success": True,
        "message": "Training started for all models",
        "models": models_to_train
    }


@router.get("/models/{model_name}/logs")
async def get_model_logs(model_name: str):
    """Get training logs for a specific model"""
    if model_name not in MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Model {model_name} not found")
    
    logs = model_manager.get_training_logs(model_name)
    status = model_manager.get_model_status(model_name)
    
    return {
        "model_name": model_name,
        "status": status.value,
        "logs": logs
    }
