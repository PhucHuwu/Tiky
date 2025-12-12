"""
MongoDB Connection Module
Handles database connections and provides reusable client
"""
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import logging

from config import settings

logger = logging.getLogger(__name__)


class MongoDBConnection:
    """Singleton MongoDB connection manager"""
    
    _instance: Optional['MongoDBConnection'] = None
    _client: Optional[MongoClient] = None
    _async_client: Optional[AsyncIOMotorClient] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def connect(self) -> MongoClient:
        """Create synchronous MongoDB connection"""
        if self._client is None:
            try:
                self._client = MongoClient(settings.mongodb_uri)
                # Test connection
                self._client.admin.command('ping')
                logger.info(f"Connected to MongoDB at {settings.mongodb_uri}")
            except Exception as e:
                logger.error(f"Failed to connect to MongoDB: {e}")
                raise
        return self._client
    
    def connect_async(self) -> AsyncIOMotorClient:
        """Create asynchronous MongoDB connection"""
        if self._async_client is None:
            try:
                self._async_client = AsyncIOMotorClient(settings.mongodb_uri)
                logger.info(f"Async connected to MongoDB at {settings.mongodb_uri}")
            except Exception as e:
                logger.error(f"Failed to create async MongoDB connection: {e}")
                raise
        return self._async_client
    
    def get_database(self) -> Database:
        """Get synchronous database instance"""
        client = self.connect()
        return client[settings.mongodb_db]
    
    def get_async_database(self) -> AsyncIOMotorDatabase:
        """Get asynchronous database instance"""
        client = self.connect_async()
        return client[settings.mongodb_db]
    
    def close(self):
        """Close all connections"""
        if self._client:
            self._client.close()
            self._client = None
            logger.info("Closed synchronous MongoDB connection")
        if self._async_client:
            self._async_client.close()
            self._async_client = None
            logger.info("Closed asynchronous MongoDB connection")


# Global connection instance
mongo_connection = MongoDBConnection()


def get_db() -> Database:
    """Get synchronous database - for use in sync contexts"""
    return mongo_connection.get_database()


def get_async_db() -> AsyncIOMotorDatabase:
    """Get async database - for use in FastAPI endpoints"""
    return mongo_connection.get_async_database()


def get_collection(name: str) -> Collection:
    """Get a specific collection by name"""
    db = get_db()
    return db[name]


# Collection names constants
BOOKS_COLLECTION = "books"
RATINGS_COLLECTION = "ratings"
USERS_COLLECTION = "users"
MODELS_COLLECTION = "models"
TRAINING_HISTORY_COLLECTION = "training_history"
