"""
Dataset Download Module
Downloads the Book Recommendation dataset from Kaggle
"""
import os
import sys
from pathlib import Path
import logging
import zipfile
import shutil
import requests

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings, DATA_DIR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATASET_URL = "https://www.kaggle.com/api/v1/datasets/download/arashnic/book-recommendation-dataset"
DATASET_NAME = "arashnic/book-recommendation-dataset"


def setup_kaggle_credentials():
    """Set up Kaggle API credentials from environment variables"""
    os.environ['KAGGLE_USERNAME'] = settings.kaggle_username
    os.environ['KAGGLE_KEY'] = settings.kaggle_key
    logger.info("Kaggle credentials configured")


def download_with_kagglehub():
    """Download using kagglehub library"""
    import kagglehub
    
    logger.info("Downloading with kagglehub...")
    path = kagglehub.dataset_download(DATASET_NAME)
    logger.info(f"Dataset downloaded to: {path}")
    return Path(path)


def download_with_requests():
    """Download using requests (requires Kaggle API credentials)"""
    logger.info("Downloading with requests...")
    
    # Create data directory
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = DATA_DIR / "book-recommendation-dataset.zip"
    
    # Download with authentication
    auth = (settings.kaggle_username, settings.kaggle_key)
    
    response = requests.get(DATASET_URL, auth=auth, stream=True)
    response.raise_for_status()
    
    # Save zip file
    with open(zip_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    
    logger.info(f"Downloaded to: {zip_path}")
    
    # Extract zip
    logger.info("Extracting files...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(DATA_DIR)
    
    # Remove zip file
    zip_path.unlink()
    
    logger.info(f"Extracted to: {DATA_DIR}")
    return DATA_DIR


def download_dataset():
    """
    Download the book recommendation dataset from Kaggle
    Tries kagglehub first, falls back to requests
    """
    # Try kagglehub first
    try:
        return download_with_kagglehub()
    except Exception as e:
        logger.warning(f"kagglehub failed: {e}")
    
    # Fallback to requests
    try:
        if settings.kaggle_username and settings.kaggle_key:
            return download_with_requests()
        else:
            raise ValueError("Kaggle credentials not set in .env")
    except Exception as e:
        logger.error(f"requests download failed: {e}")
        raise


def get_dataset_path() -> Path:
    """
    Get the path to the dataset directory.
    First checks if dataset exists locally, otherwise downloads it.
    """
    # Check if CSV files exist in DATA_DIR
    if DATA_DIR.exists():
        csv_files = list(DATA_DIR.glob("*.csv"))
        if csv_files:
            logger.info(f"Found dataset at: {DATA_DIR}")
            return DATA_DIR
    
    # Check in common kagglehub cache locations
    possible_paths = [
        Path.home() / ".cache" / "kagglehub" / "datasets" / "arashnic" / "book-recommendation-dataset",
        Path.home() / ".kaggle" / "datasets" / "arashnic" / "book-recommendation-dataset",
    ]
    
    for path in possible_paths:
        if path.exists():
            # Check for versions subdirectory
            for subdir in path.iterdir():
                if subdir.is_dir():
                    csv_files = list(subdir.glob("*.csv"))
                    if csv_files:
                        logger.info(f"Found dataset at: {subdir}")
                        return subdir
            csv_files = list(path.rglob("*.csv"))
            if csv_files:
                logger.info(f"Found dataset at: {path}")
                return path
    
    # Dataset not found, download it
    logger.info("Dataset not found locally, downloading...")
    return download_dataset()


def get_books_file() -> Path:
    """Get path to Books.csv file"""
    dataset_path = get_dataset_path()
    
    # Search for Books.csv (case insensitive)
    for f in dataset_path.rglob("*"):
        if f.name.lower() == "books.csv":
            return f
    
    raise FileNotFoundError("Books.csv not found in dataset")


def get_ratings_file() -> Path:
    """Get path to Ratings.csv file"""
    dataset_path = get_dataset_path()
    
    # Search for Ratings.csv (case insensitive)
    for f in dataset_path.rglob("*"):
        if f.name.lower() == "ratings.csv":
            return f
    
    raise FileNotFoundError("Ratings.csv not found in dataset")


def get_users_file() -> Path:
    """Get path to Users.csv file"""
    dataset_path = get_dataset_path()
    
    # Search for Users.csv (case insensitive)
    for f in dataset_path.rglob("*"):
        if f.name.lower() == "users.csv":
            return f
    
    raise FileNotFoundError("Users.csv not found in dataset")


if __name__ == "__main__":
    # Run as script to download dataset
    print("=" * 50)
    print("Tiky Book Recommendation - Dataset Downloader")
    print("=" * 50)
    
    if settings.kaggle_username and settings.kaggle_key:
        setup_kaggle_credentials()
    
    try:
        dataset_path = download_dataset()
        print(f"\nDataset downloaded successfully!")
        print(f"  Location: {dataset_path}")
        
        # Show file info
        books_file = get_books_file()
        ratings_file = get_ratings_file()
        
        print(f"\n  Books file: {books_file}")
        print(f"  Ratings file: {ratings_file}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("\nMake sure you have:")
        print("  1. pip install kagglehub")
        print("  2. Or set KAGGLE_USERNAME and KAGGLE_KEY in .env")


