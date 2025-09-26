#!/usr/bin/env python3
"""
FastAPI приложение для системы рекомендаций изображений.
Предоставляет API для поиска похожих изображений и поиска по элементам.
"""

import os
import logging
from typing import List, Optional
from pathlib import Path
import uvicorn
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import (
    SearchRequest, 
    ElementSearchRequest, 
    SearchResponse, 
    ImageInfo, 
    SearchType,
    IndexingStatus
)
from image_processor import ImageProcessor
from vector_db import VectorDatabase
from config import (
    API_HOST, 
    API_PORT, 
    IMAGES_BASE_PATH, 
    IMAGES_URL_BASE,
    MAX_RESULTS
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем FastAPI приложение
app = FastAPI(
    title="Image Recommendation API",
    description="API для поиска похожих изображений и поиска по элементам",
    version="1.0.0"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем статические файлы для изображений
if os.path.exists(IMAGES_BASE_PATH):
    app.mount("/static/images", StaticFiles(directory=IMAGES_BASE_PATH), name="images")

# Глобальные объекты
image_processor = None
vector_db = None

@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске приложения"""
    global image_processor, vector_db
    
    try:
        logger.info("Инициализация сервисов...")
        
        # Инициализируем процессор изображений
        image_processor = ImageProcessor()
        logger.info("ImageProcessor инициализирован")
        
        # Инициализируем векторную базу данных
        vector_db = VectorDatabase()
        logger.info("VectorDatabase инициализирована")
        
        logger.info("Все сервисы успешно инициализированы")
        
    except Exception as e:
        logger.error(f"Ошибка при инициализации: {e}")
        raise

def get_image_processor() -> ImageProcessor:
    """Dependency для получения процессора изображений"""
    if image_processor is None:
        raise HTTPException(status_code=500, detail="ImageProcessor не инициализирован")
    return image_processor

def get_vector_db() -> VectorDatabase:
    """Dependency для получения векторной базы данных"""
    if vector_db is None:
        raise HTTPException(status_code=500, detail="VectorDatabase не инициализирована")
    return vector_db

def get_image_url(filename: str) -> str:
    """Генерирует URL для изображения"""
    return f"{IMAGES_URL_BASE}/{filename}"

@app.get("/", response_model=dict)
async def root():
    """Корневой эндпоинт с информацией об API"""
    return {
        "message": "Image Recommendation API",
        "version": "1.0.0",
        "endpoints": {
            "recommend": "/recommend/{image_id}",
            "search_element": "/search-by-element",
            "health": "/health",
            "stats": "/stats"
        }
    }

@app.get("/health")
async def health_check():
    """Проверка состояния сервиса"""
    try:
        # Проверяем доступность векторной базы
        db_info = vector_db.get_collection_info()
        
        return {
            "status": "healthy",
            "vector_db": "connected",
            "collection_info": db_info
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.get("/stats")
async def get_stats(vector_db: VectorDatabase = Depends(get_vector_db)):
    """Получение статистики о базе данных"""
    try:
        info = vector_db.get_collection_info()
        return {
            "collection_name": vector_db.collection_name,
            "vectors_count": info.get("vectors_count", 0),
            "status": info.get("status", "unknown")
        }
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/recommend/{image_id}", response_model=SearchResponse)
async def recommend_similar_images(
    image_id: str,
    limit: int = Query(default=10, ge=1, le=MAX_RESULTS),
    include_tags: bool = Query(default=True),
    vector_db: VectorDatabase = Depends(get_vector_db)
):
    """
    Рекомендация похожих изображений на основе выбранного изображения.
    
    Args:
        image_id: ID изображения для поиска похожих
        limit: Максимальное количество результатов
        include_tags: Учитывать ли теги при поиске
    """
    try:
        # Получаем информацию об исходном изображении
        source_image = vector_db.get_image_by_id(image_id)
        if not source_image:
            raise HTTPException(status_code=404, detail=f"Изображение с ID {image_id} не найдено")
        
        # Получаем вектор исходного изображения
        # Для этого нужно найти его в базе и получить эмбеддинг
        # Пока используем простой поиск по ID
        search_results = vector_db.search_similar_images(
            query_embedding=[],  # Здесь должен быть вектор исходного изображения
            limit=limit + 1,  # +1 чтобы исключить само изображение
            filter_tags=source_image.get("tags") if include_tags else None
        )
        
        # Исключаем исходное изображение из результатов
        results = []
        for result in search_results:
            if result["id"] != image_id:
                results.append(ImageInfo(
                    id=result["id"],
                    filename=result["filename"],
                    url=get_image_url(result["filename"]),
                    tags=result["tags"],
                    metadata=result["metadata"]
                ))
        
        return SearchResponse(
            results=results[:limit],
            total_found=len(results),
            search_type=SearchType.RECOMMEND,
            query_info={
                "source_image_id": image_id,
                "source_filename": source_image["filename"],
                "include_tags": include_tags
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при поиске похожих изображений: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search-by-element", response_model=SearchResponse)
async def search_by_element(
    request: ElementSearchRequest,
    image_processor: ImageProcessor = Depends(get_image_processor),
    vector_db: VectorDatabase = Depends(get_vector_db)
):
    """
    Поиск изображений по выбранному элементу (области) на изображении.
    
    Args:
        request: Запрос с координатами области для поиска
    """
    try:
        # Получаем информацию об исходном изображении
        source_image = vector_db.get_image_by_id(request.image_id)
        if not source_image:
            raise HTTPException(status_code=404, detail=f"Изображение с ID {request.image_id} не найдено")
        
        # Получаем путь к файлу изображения
        image_path = source_image["metadata"].get("filepath")
        if not image_path or not os.path.exists(image_path):
            raise HTTPException(status_code=404, detail="Файл изображения не найден")
        
        # Обрабатываем выбранную область
        region_embedding = image_processor.process_image_region(
            image_path=image_path,
            x=request.x,
            y=request.y,
            width=request.width,
            height=request.height
        )
        
        if not region_embedding:
            raise HTTPException(status_code=500, detail="Не удалось обработать выбранную область")
        
        # Ищем похожие изображения по вектору области
        search_results = vector_db.search_similar_images(
            query_embedding=region_embedding,
            limit=request.limit
        )
        
        # Формируем результаты
        results = []
        for result in search_results:
            results.append(ImageInfo(
                id=result["id"],
                filename=result["filename"],
                url=get_image_url(result["filename"]),
                tags=result["tags"],
                metadata=result["metadata"]
            ))
        
        return SearchResponse(
            results=results,
            total_found=len(results),
            search_type=SearchType.ELEMENT,
            query_info={
                "source_image_id": request.image_id,
                "region_coordinates": {
                    "x": request.x,
                    "y": request.y,
                    "width": request.width,
                    "height": request.height
                }
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при поиске по элементу: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/image/{image_id}")
async def get_image_info(
    image_id: str,
    vector_db: VectorDatabase = Depends(get_vector_db)
):
    """Получение информации об изображении по ID"""
    try:
        image_info = vector_db.get_image_by_id(image_id)
        if not image_info:
            raise HTTPException(status_code=404, detail=f"Изображение с ID {image_id} не найдено")
        
        return {
            "id": image_info["id"],
            "filename": image_info["filename"],
            "url": get_image_url(image_info["filename"]),
            "tags": image_info["tags"],
            "metadata": image_info["metadata"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при получении информации об изображении: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/image/{image_id}")
async def delete_image(
    image_id: str,
    vector_db: VectorDatabase = Depends(get_vector_db)
):
    """Удаление изображения из базы данных"""
    try:
        success = vector_db.delete_image(image_id)
        if not success:
            raise HTTPException(status_code=500, detail="Не удалось удалить изображение")
        
        return {"message": f"Изображение {image_id} успешно удалено"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при удалении изображения: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level="info"
    )

