import os
import hashlib
from typing import List, Tuple, Optional, Dict, Any
import numpy as np
from PIL import Image
import cv2
import torch
from sentence_transformers import SentenceTransformer
import logging
from config import CLIP_MODEL_NAME, IMAGES_BASE_PATH

logger = logging.getLogger(__name__)

class ImageProcessor:
    def __init__(self):
        """Инициализация модели CLIP для обработки изображений"""
        try:
            self.model = SentenceTransformer(CLIP_MODEL_NAME)
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model.to(self.device)
            logger.info(f"Модель CLIP загружена на устройство: {self.device}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке модели CLIP: {e}")
            raise
    
    def generate_image_id(self, filepath: str) -> str:
        """Генерирует уникальный ID для изображения на основе пути"""
        return hashlib.md5(filepath.encode()).hexdigest()
    
    def extract_tags_from_filename(self, filename: str) -> List[str]:
        """Извлекает теги из имени файла (простая реализация)"""
        # Убираем расширение и разделяем по подчеркиваниям или дефисам
        name_without_ext = os.path.splitext(filename)[0]
        tags = []
        
        # Разделяем по различным разделителям
        for separator in ['_', '-', ' ']:
            if separator in name_without_ext:
                tags.extend([tag.strip().lower() for tag in name_without_ext.split(separator)])
                break
        
        # Если не нашли разделителей, используем весь файл как один тег
        if not tags:
            tags = [name_without_ext.lower()]
        
        # Фильтруем пустые теги
        tags = [tag for tag in tags if tag and len(tag) > 1]
        
        return tags[:5]  # Ограничиваем количество тегов
    
    def load_and_preprocess_image(self, image_path: str) -> Optional[np.ndarray]:
        """Загружает и предобрабатывает изображение"""
        try:
            # Загружаем изображение
            image = Image.open(image_path).convert('RGB')
            
            # Изменяем размер для CLIP (обычно 224x224)
            image = image.resize((224, 224), Image.Resampling.LANCZOS)
            
            # Конвертируем в numpy array
            image_array = np.array(image)
            
            return image_array
        except Exception as e:
            logger.error(f"Ошибка при загрузке изображения {image_path}: {e}")
            return None
    
    def crop_image_region(
        self, 
        image_path: str, 
        x: int, 
        y: int, 
        width: int, 
        height: int
    ) -> Optional[np.ndarray]:
        """Обрезает область изображения по заданным координатам"""
        try:
            # Загружаем изображение
            image = Image.open(image_path).convert('RGB')
            
            # Обрезаем область
            cropped = image.crop((x, y, x + width, y + height))
            
            # Изменяем размер для CLIP
            cropped = cropped.resize((224, 224), Image.Resampling.LANCZOS)
            
            # Конвертируем в numpy array
            cropped_array = np.array(cropped)
            
            return cropped_array
        except Exception as e:
            logger.error(f"Ошибка при обрезке изображения {image_path}: {e}")
            return None
    
    def generate_embedding(self, image_array: np.ndarray) -> Optional[List[float]]:
        """Генерирует векторное представление изображения"""
        try:
            # Конвертируем в PIL Image для sentence-transformers
            image = Image.fromarray(image_array)
            
            # Генерируем эмбеддинг
            embedding = self.model.encode([image], convert_to_tensor=True)
            
            # Конвертируем в список
            embedding_list = embedding[0].cpu().numpy().tolist()
            
            return embedding_list
        except Exception as e:
            logger.error(f"Ошибка при генерации эмбеддинга: {e}")
            return None
    
    def process_image(self, image_path: str) -> Optional[Dict[str, Any]]:
        """Полная обработка изображения: загрузка, генерация эмбеддинга и тегов"""
        try:
            # Генерируем ID
            image_id = self.generate_image_id(image_path)
            
            # Загружаем и предобрабатываем изображение
            image_array = self.load_and_preprocess_image(image_path)
            if image_array is None:
                return None
            
            # Генерируем эмбеддинг
            embedding = self.generate_embedding(image_array)
            if embedding is None:
                return None
            
            # Извлекаем теги из имени файла
            filename = os.path.basename(image_path)
            tags = self.extract_tags_from_filename(filename)
            
            # Создаем метаданные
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
    
    def process_image_region(
        self, 
        image_path: str, 
        x: int, 
        y: int, 
        width: int, 
        height: int
    ) -> Optional[List[float]]:
        """Обрабатывает обрезанную область изображения и возвращает эмбеддинг"""
        try:
            # Обрезаем область
            cropped_array = self.crop_image_region(image_path, x, y, width, height)
            if cropped_array is None:
                return None
            
            # Генерируем эмбеддинг
            embedding = self.generate_embedding(cropped_array)
            
            return embedding
        except Exception as e:
            logger.error(f"Ошибка при обработке области изображения: {e}")
            return None

