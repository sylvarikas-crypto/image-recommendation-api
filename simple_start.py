#!/usr/bin/env python3
"""
Упрощенный запуск системы рекомендаций изображений без Docker.
Использует встроенную векторную базу данных на основе numpy.
"""

import os
import sys
import time
import logging
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import hashlib
from PIL import Image
import torch
from sentence_transformers import SentenceTransformer
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Простая векторная база данных на основе numpy
class SimpleVectorDB:
    def __init__(self):
        self.vectors = []
        self.metadata = []
        self.ids = []
    
    def add_vector(self, vector: List[float], metadata: Dict[str, Any], vector_id: str):
        self.vectors.append(vector)
        self.metadata.append(metadata)
        self.ids.append(vector_id)
        logger.info(f"Добавлен вектор {vector_id}")
    
    def search_similar(self, query_vector: List[float], limit: int = 10) -> List[Dict[str, Any]]:
        if not self.vectors:
            return []
        
        # Простой поиск по косинусному сходству
        query_np = np.array(query_vector)
        vectors_np = np.array(self.vectors)
        
        # Нормализация векторов
        query_norm = query_np / np.linalg.norm(query_np)
        vectors_norm = vectors_np / np.linalg.norm(vectors_np, axis=1, keepdims=True)
        
        # Вычисление косинусного сходства
        similarities = np.dot(vectors_norm, query_norm)
        
        # Сортировка по убыванию сходства
        indices = np.argsort(similarities)[::-1][:limit]
        
        results = []
        for idx in indices:
            results.append({
                "id": self.ids[idx],
                "score": float(similarities[idx]),
                "metadata": self.metadata[idx]
            })
        
        return results

# Простой процессор изображений
class SimpleImageProcessor:
    def __init__(self):
        try:
            self.model = SentenceTransformer("clip-ViT-B-32")
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model.to(self.device)
            logger.info(f"Модель CLIP загружена на устройство: {self.device}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке модели CLIP: {e}")
            raise
    
    def generate_image_id(self, filepath: str) -> str:
        return hashlib.md5(filepath.encode()).hexdigest()
    
    def extract_tags_from_filename(self, filename: str) -> List[str]:
        name_without_ext = os.path.splitext(filename)[0]
        tags = []
        
        for separator in ['_', '-', ' ']:
            if separator in name_without_ext:
                tags.extend([tag.strip().lower() for tag in name_without_ext.split(separator)])
                break
        
        if not tags:
            tags = [name_without_ext.lower()]
        
        tags = [tag for tag in tags if tag and len(tag) > 1]
        return tags[:5]
    
    def load_and_preprocess_image(self, image_path: str) -> Optional[np.ndarray]:
        try:
            image = Image.open(image_path).convert('RGB')
            image = image.resize((224, 224), Image.Resampling.LANCZOS)
            return np.array(image)
        except Exception as e:
            logger.error(f"Ошибка при загрузке изображения {image_path}: {e}")
            return None
    
    def generate_embedding(self, image_array: np.ndarray) -> Optional[List[float]]:
        try:
            image = Image.fromarray(image_array)
            embedding = self.model.encode([image], convert_to_tensor=True)
            return embedding[0].cpu().numpy().tolist()
        except Exception as e:
            logger.error(f"Ошибка при генерации эмбеддинга: {e}")
            return None
    
    def process_image(self, image_path: str) -> Optional[Dict[str, Any]]:
        try:
            image_id = self.generate_image_id(image_path)
            image_array = self.load_and_preprocess_image(image_path)
            if image_array is None:
                return None
            
            embedding = self.generate_embedding(image_array)
            if embedding is None:
                return None
            
            filename = os.path.basename(image_path)
            tags = self.extract_tags_from_filename(filename)
            
            metadata = {
                "filepath": image_path,
                "filename": filename,
                "file_size": os.path.getsize(image_path),
                "image_size": image_array.shape[:2]
            }
            
            return {
                "id": image_id,
                "embedding": embedding,
                "filename": filename,
                "tags": tags,
                "metadata": metadata
            }
        except Exception as e:
            logger.error(f"Ошибка при обработке изображения {image_path}: {e}")
            return None

# Pydantic модели
class SearchRequest(BaseModel):
    image_id: str
    limit: Optional[int] = 10

class ElementSearchRequest(BaseModel):
    image_id: str
    x: int
    y: int
    width: int
    height: int
    limit: Optional[int] = 10

class SearchResponse(BaseModel):
    results: List[Dict[str, Any]]
    total_found: int
    search_type: str

# FastAPI приложение
app = FastAPI(title="Simple Image Recommendation API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Глобальные объекты
vector_db = SimpleVectorDB()
image_processor = SimpleImageProcessor()
images_path = Path("images")

# Подключение статических файлов
if images_path.exists():
    app.mount("/static/images", StaticFiles(directory=images_path), name="images")

@app.get("/")
async def root():
    return {
        "message": "Simple Image Recommendation API",
        "version": "1.0.0",
        "status": "running",
        "vectors_count": len(vector_db.vectors)
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "vectors_count": len(vector_db.vectors),
        "model_loaded": True
    }

@app.get("/stats")
async def get_stats():
    return {
        "vectors_count": len(vector_db.vectors),
        "status": "active"
    }

@app.get("/recommend/{image_id}", response_model=SearchResponse)
async def recommend_similar_images(image_id: str, limit: int = Query(default=10, ge=1, le=20)):
    try:
        # Находим вектор по ID
        if image_id not in vector_db.ids:
            raise HTTPException(status_code=404, detail=f"Изображение с ID {image_id} не найдено")
        
        idx = vector_db.ids.index(image_id)
        query_vector = vector_db.vectors[idx]
        
        # Ищем похожие
        search_results = vector_db.search_similar(query_vector, limit + 1)
        
        # Исключаем исходное изображение
        results = []
        for result in search_results:
            if result["id"] != image_id:
                results.append({
                    "id": result["id"],
                    "filename": result["metadata"]["filename"],
                    "url": f"http://localhost:8000/static/images/{result['metadata']['filename']}",
                    "tags": result["metadata"].get("tags", []),
                    "metadata": result["metadata"]
                })
        
        return SearchResponse(
            results=results[:limit],
            total_found=len(results),
            search_type="recommend"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при поиске похожих изображений: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search-by-element", response_model=SearchResponse)
async def search_by_element(request: ElementSearchRequest):
    try:
        # Находим изображение по ID
        if request.image_id not in vector_db.ids:
            raise HTTPException(status_code=404, detail=f"Изображение с ID {request.image_id} не найдено")
        
        idx = vector_db.ids.index(request.image_id)
        metadata = vector_db.metadata[idx]
        image_path = metadata["filepath"]
        
        # Обрезаем область
        image = Image.open(image_path).convert('RGB')
        cropped = image.crop((request.x, request.y, request.x + request.width, request.y + request.height))
        cropped = cropped.resize((224, 224), Image.Resampling.LANCZOS)
        
        # Генерируем эмбеддинг для области
        region_embedding = image_processor.generate_embedding(np.array(cropped))
        if not region_embedding:
            raise HTTPException(status_code=500, detail="Не удалось обработать выбранную область")
        
        # Ищем похожие
        search_results = vector_db.search_similar(region_embedding, request.limit)
        
        results = []
        for result in search_results:
            results.append({
                "id": result["id"],
                "filename": result["metadata"]["filename"],
                "url": f"http://localhost:8000/static/images/{result['metadata']['filename']}",
                "tags": result["metadata"].get("tags", []),
                "metadata": result["metadata"]
            })
        
        return SearchResponse(
            results=results,
            total_found=len(results),
            search_type="element"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при поиске по элементу: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def index_images():
    """Индексация изображений"""
    if not images_path.exists():
        logger.error(f"Папка {images_path} не существует!")
        return
    
    supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
    image_files = []
    
    for file_path in images_path.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in supported_formats:
            image_files.append(file_path)
    
    logger.info(f"Найдено {len(image_files)} изображений для обработки")
    
    processed = 0
    failed = 0
    
    for image_path in image_files:
        try:
            result = image_processor.process_image(str(image_path))
            if result:
                vector_db.add_vector(
                    result["embedding"],
                    {
                        "filename": result["filename"],
                        "tags": result["tags"],
                        "metadata": result["metadata"]
                    },
                    result["id"]
                )
                processed += 1
            else:
                failed += 1
        except Exception as e:
            logger.error(f"Ошибка при обработке {image_path}: {e}")
            failed += 1
    
    logger.info(f"Обработка завершена: {processed} успешно, {failed} ошибок")

def main():
    """Главная функция"""
    print("🚀 Запуск упрощенной системы рекомендаций изображений")
    print("=" * 60)
    
    # Проверяем наличие изображений
    if not images_path.exists():
        print(f"❌ Папка {images_path} не существует!")
        print("Создайте папку images/ и поместите туда изображения")
        return
    
    # Индексация изображений
    print("📸 Индексация изображений...")
    index_images()
    
    if len(vector_db.vectors) == 0:
        print("❌ Нет изображений для индексации!")
        print("Поместите изображения в папку images/")
        return
    
    print(f"✅ Проиндексировано {len(vector_db.vectors)} изображений")
    print("🌐 Запуск API сервера...")
    print("📖 Документация: http://localhost:8000/docs")
    print("🔍 API: http://localhost:8000")
    print("=" * 60)
    
    # Запуск сервера
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    main()
