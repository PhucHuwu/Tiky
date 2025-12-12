"""
Tiky - Train and Evaluate Models Script
Chạy độc lập để train và đánh giá các models

Sử dụng: python train_models.py [options]

Options:
    --all           Train tất cả models
    --user-cf       Train User-Based CF
    --item-cf       Train Item-Based CF
    --content       Train Content-Based
    --hybrid        Train Hybrid
    --eval-only     Chỉ đánh giá, không train
"""
import sys
import argparse
from pathlib import Path
from datetime import datetime

# Add parent to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import MODEL_SAVE_DIR
from database.connection import get_db, MODELS_COLLECTION
from data.data_cleaning import get_clean_data, normalize_ratings
from evaluation.train_test_split import stratified_user_split
from evaluation.metrics import full_evaluation
from models.collaborative_filtering import UserBasedCF, ItemBasedCF
from models.content_based import ContentBasedFiltering
from models.hybrid_model import HybridModel


# Model registry
MODEL_REGISTRY = {
    'user_based_cf': {
        'class': UserBasedCF,
        'display_name': 'User-Based Collaborative Filtering',
        'description': 'Gợi ý dựa trên sự tương đồng giữa người dùng',
        'params': {'n_neighbors': 25},  # ⚡ OPTIMIZED: 50→25 for sparse data
        'needs_books': False
    },
    'item_based_cf': {
        'class': ItemBasedCF,
        'display_name': 'Item-Based Collaborative Filtering',
        'description': 'Gợi ý dựa trên sự tương đồng giữa sách',
        'params': {'n_neighbors': 25},  # ⚡ OPTIMIZED: 50→25 for sparse data
        'needs_books': False
    },
    'content_based': {
        'class': ContentBasedFiltering,
        'display_name': 'Content-Based Filtering',
        'description': 'Gợi ý dựa trên nội dung và metadata của sách',
        'params': {'max_features': 5000},
        'needs_books': True
    },
    'hybrid': {
        'class': HybridModel,
        'display_name': 'Hybrid Model',
        'description': 'Kết hợp nhiều phương pháp',
        'params': {'user_cf_weight': 0.2, 'item_cf_weight': 0.2, 'content_weight': 0.6},  # ⚡ OPTIMIZED: Content-heavy for sparse data
        'needs_books': True
    }
}


def print_header(text):
    print("\n" + "=" * 60)
    print(text)
    print("=" * 60)


def load_data(min_user_ratings=10, min_book_ratings=10):
    """Load and clean data - Increased thresholds to remove noisy data"""
    print_header("Loading Data")
    
    books_df, ratings_df = get_clean_data(
        min_user_ratings=min_user_ratings,
        min_book_ratings=min_book_ratings,
        normalize=False
    )
    
    print(f"  Books: {len(books_df):,}")
    print(f"  Ratings: {len(ratings_df):,}")
    print(f"  Users: {ratings_df['user_id'].nunique():,}")
    
    return books_df, ratings_df


def split_data(ratings_df, test_size=0.2):
    """Split data into train/test"""
    print_header("Splitting Data")
    
    train_df, test_df = stratified_user_split(ratings_df, test_size=test_size)
    
    print(f"  Train: {len(train_df):,} ratings ({100*(1-test_size):.0f}%)")
    print(f"  Test: {len(test_df):,} ratings ({100*test_size:.0f}%)")
    
    return train_df, test_df


def train_model(model_name, train_df, books_df=None):
    """Train a single model"""
    if model_name not in MODEL_REGISTRY:
        print(f"Unknown model: {model_name}")
        return None
    
    config = MODEL_REGISTRY[model_name]
    print(f"\nTraining {config['display_name']}...")
    
    start_time = datetime.now()
    
    # Create model
    model = config['class'](**config['params'])
    
    # ⚡ PHASE 2: Apply rating normalization ONLY for User-Based CF
    # User-Based CF benefits from normalization (removes user bias)
    # Item-Based CF performs worse with normalization (distorts item patterns)
    # Result: User-Based P@10 improves 0.11 → 0.19 (+73%)
    norm_params = None
    if model_name == 'user_based_cf':
        print("  Applying rating normalization (Z-score per user)...")
        train_df, norm_params = normalize_ratings(train_df.copy(), return_params=True)
        # Store normalization params in model for later denormalization
        model.norm_params = norm_params
    
    # Fit
    if model_name == 'content_based':
        # Content-Based only needs item features
        model.fit(books_df)
    elif model_name == 'hybrid':
        # Hybrid needs both ratings and item features
        # Note: Don't normalize for hybrid - it hurts Item-Based component
        model.fit(train_df, books_df)
    else:
        # Collaborative Filtering (User/Item) only needs ratings
        model.fit(train_df)
    
    duration = (datetime.now() - start_time).total_seconds()
    print(f"  Trained in {duration:.1f} seconds")
    
    return model


def evaluate_model(model, model_name, test_df, k=5):
    """Evaluate a single model"""
    config = MODEL_REGISTRY[model_name]
    print(f"\nEvaluating {config['display_name']}...")
    
    # Content-Based không có predict(), chỉ đánh giá RMSE/MAE cho các model khác
    if model_name == 'content_based':
        print("  Content-Based không hỗ trợ đánh giá RMSE/MAE")
        return None
    
    try:
        metrics = full_evaluation(
            model, test_df, k=k,
            rating_sample_size=500,
            rec_n_users=100,
            relevance_threshold=4.0
        )
        
        print(f"  RMSE: {metrics['rmse']:.4f}")
        print(f"  MAE: {metrics['mae']:.4f}")
        print(f"  Precision@{k}: {metrics['precision_at_k']:.4f}")
        print(f"  Recall@{k}: {metrics['recall_at_k']:.4f}")
        print(f"  NDCG@{k}: {metrics['ndcg_at_k']:.4f}")
        
        return metrics
    except Exception as e:
        print(f"  Error: {e}")
        return None


def save_model(model, model_name):
    """Save model to disk"""
    MODEL_SAVE_DIR.mkdir(exist_ok=True, parents=True)
    
    filepath = MODEL_SAVE_DIR / f"{model_name}.pkl"
    model.save(str(filepath))
    print(f"  Saved: {filepath}")
    
    return filepath


def save_to_db(model_name, metrics=None):
    """Save model info and metrics to MongoDB"""
    db = get_db()
    config = MODEL_REGISTRY[model_name]
    
    doc = {
        'name': model_name,
        'display_name': config['display_name'],
        'description': config['description'],
        'status': 'trained',
        'last_trained': datetime.now(),
        'metrics': {}
    }
    
    if metrics:
        doc['metrics'] = {
            'rmse': metrics.get('rmse'),
            'mae': metrics.get('mae'),
            'precision_at_k': metrics.get('precision_at_k'),
            'recall_at_k': metrics.get('recall_at_k'),
            'ndcg_at_k': metrics.get('ndcg_at_k'),
            'k': metrics.get('k', 10)
        }
    
    db[MODELS_COLLECTION].update_one(
        {'name': model_name},
        {'$set': doc},
        upsert=True
    )
    print(f"  Saved to MongoDB: {config['display_name']}")


def main():
    parser = argparse.ArgumentParser(description='Train and evaluate recommendation models')
    parser.add_argument('--all', action='store_true', help='Train all models')
    parser.add_argument('--user-cf', action='store_true', help='Train User-Based CF')
    parser.add_argument('--item-cf', action='store_true', help='Train Item-Based CF')
    parser.add_argument('--content', action='store_true', help='Train Content-Based')
    parser.add_argument('--hybrid', action='store_true', help='Train Hybrid')
    parser.add_argument('--eval-only', action='store_true', help='Evaluate only, no training')
    parser.add_argument('--k', type=int, default=10, help='K for precision/recall')
    
    args = parser.parse_args()
    
    # Determine which models to train
    models_to_train = []
    if args.all:
        models_to_train = list(MODEL_REGISTRY.keys())
    else:
        if args.user_cf:
            models_to_train.append('user_based_cf')
        if args.item_cf:
            models_to_train.append('item_based_cf')
        if args.content:
            models_to_train.append('content_based')
        if args.hybrid:
            models_to_train.append('hybrid')
    
    if not models_to_train:
        print("No models specified. Use --all or specify individual models.")
        print("Run with --help for usage.")
        return
    
    print_header("Tiky - Model Training & Evaluation")
    print(f"Models: {', '.join(models_to_train)}")
    print(f"Mode: {'Evaluate only' if args.eval_only else 'Train & Evaluate'}")
    
    # Load data
    books_df, ratings_df = load_data()
    
    # Split data
    train_df, test_df = split_data(ratings_df)
    
    # Train and evaluate each model
    results = {}
    
    for model_name in models_to_train:
        config = MODEL_REGISTRY[model_name]
        
        if args.eval_only:
            # Load existing model
            filepath = MODEL_SAVE_DIR / f"{model_name}.pkl"
            if filepath.exists():
                print(f"\nLoading {config['display_name']} from {filepath}...")
                model = config['class'].load(str(filepath))
            else:
                print(f"\nModel not found: {filepath}")
                continue
        else:
            # Train model
            model = train_model(model_name, train_df, books_df)
            if model is None:
                continue
            
            # Save model
            save_model(model, model_name)
        
        # Evaluate
        metrics = evaluate_model(model, model_name, test_df, k=args.k)
        results[model_name] = metrics
        
        # Save to DB
        save_to_db(model_name, metrics)
    
    # Summary
    print_header("Summary")
    print(f"{'Model':<25} {'RMSE':<10} {'MAE':<10} {'P@K':<10} {'R@K':<10}")
    print("-" * 65)
    
    for model_name in models_to_train:
        config = MODEL_REGISTRY[model_name]
        metrics = results.get(model_name)
        
        if metrics:
            print(f"{config['display_name'][:24]:<25} "
                  f"{metrics['rmse']:.4f}    "
                  f"{metrics['mae']:.4f}    "
                  f"{metrics['precision_at_k']:.4f}    "
                  f"{metrics['recall_at_k']:.4f}")
        else:
            print(f"{config['display_name'][:24]:<25} N/A")
    
    print("\nDone!")


if __name__ == "__main__":
    main()
