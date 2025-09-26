import os
import uuid
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams, PointStruct
import logging
from config import QDRANT_HOST, QDRANT_PORT, QDRANT_COLLECTION_NAME, EMBEDDING_DIMENSION

logger = logging.getLogger(__name__)

class VectorDatabase:
    def __init__(self):
        self.client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
        self.collection_name = QDRANT_COLLECTION_NAME
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self):
        """Создает коллекцию если она не существует"""
        try:
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=EMBEDDING_DIMENSION,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Создана коллекция {self.collection_name}")
            else:
                logger.info(f"Коллекция {self.collection_name} уже существует")
        except Exception as e:
            logger.error(f"Ошибка при создании коллекции: {e}")
            raise
    
    def add_image_embedding(
        self, 
        image_id: str, 
        embedding: List[float], 
        filename: str, 
        tags: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Добавляет вектор изображения в базу данных"""
        try:
            point = PointStruct(
                id=image_id,
                vector=embedding,
                payload={
                    "filename": filename,
                    "tags": tags,
                    "metadata": metadata or {}
                }
            )
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            logger.info(f"Добавлен вектор для изображения {filename}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при добавлении вектора для {filename}: {e}")
            return False
    
    def search_similar_images(
        self, 
        query_embedding: List[float], 
        limit: int = 10,
        filter_tags: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Ищет похожие изображения по вектору"""
        try:
            # Создаем фильтр по тегам если они указаны
            query_filter = None
            if filter_tags:
                query_filter = models.Filter(
                    must=[
                        models.FieldCondition(
                            key="tags",
                            match=models.MatchAny(any=filter_tags)
                        )
                    ]
                )
            
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                query_filter=query_filter,
                with_payload=True
            )
            
            results = []
            for result in search_results:
                results.append({
                    "id": result.id,
                    "score": result.score,
                    "filename": result.payload.get("filename", ""),
                    "tags": result.payload.get("tags", []),
                    "metadata": result.payload.get("metadata", {})
                })
            
            return results
        except Exception as e:
            logger.error(f"Ошибка при поиске похожих изображений: {e}")
            return []
    
    def get_image_by_id(self, image_id: str) -> Optional[Dict[str, Any]]:
        """Получает информацию об изображении по ID"""
        try:
            result = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[image_id],
                with_payload=True
            )
            
            if result:
                point = result[0]
                return {
                    "id": point.id,
                    "filename": point.payload.get("filename", ""),
                    "tags": point.payload.get("tags", []),
                    "metadata": point.payload.get("metadata", {})
                }
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении изображения {image_id}: {e}")
            return None
    
    def delete_image(self, image_id: str) -> bool:
        """Удаляет изображение из базы данных"""
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(points=[image_id])
            )
            logger.info(f"Удалено изображение {image_id}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при удалении изображения {image_id}: {e}")
            return False
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получает информацию о коллекции"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": info.config.params.vectors.size,
                "vectors_count": info.vectors_count,
                "status": info.status
            }
        except Exception as e:
            logger.error(f"Ошибка при получении информации о коллекции: {e}")
            return {}

