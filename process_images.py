#!/usr/bin/env python3
"""
Скрипт для индексации изображений в векторную базу данных.
Обрабатывает все изображения в указанной папке и создает их векторные представления.
"""

import os
import sys
import time
import logging
from pathlib import Path
from typing import List, Dict, Any
import argparse
from tqdm import tqdm

from image_processor import ImageProcessor
from vector_db import VectorDatabase
from config import IMAGES_BASE_PATH

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('indexing.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Поддерживаемые форматы изображений
SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}

class ImageIndexer:
    def __init__(self, images_path: str):
        self.images_path = Path(images_path)
        self.processor = ImageProcessor()
        self.vector_db = VectorDatabase()
        self.stats = {
            'total': 0,
            'processed': 0,
            'failed': 0,
            'skipped': 0
        }
    
    def get_image_files(self) -> List[Path]:
        """Получает список всех изображений в папке"""
        image_files = []
        
        if not self.images_path.exists():
            logger.error(f"Папка {self.images_path} не существует!")
            return image_files
        
        # Рекурсивно ищем все изображения
        for file_path in self.images_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_FORMATS:
                image_files.append(file_path)
        
        logger.info(f"Найдено {len(image_files)} изображений для обработки")
        return image_files
    
    def process_single_image(self, image_path: Path) -> bool:
        """Обрабатывает одно изображение"""
        try:
            # Проверяем, не обработано ли уже это изображение
            image_id = self.processor.generate_image_id(str(image_path))
            existing = self.vector_db.get_image_by_id(image_id)
            
            if existing:
                logger.debug(f"Изображение {image_path.name} уже обработано, пропускаем")
                self.stats['skipped'] += 1
                return True
            
            # Обрабатываем изображение
            result = self.processor.process_image(str(image_path))
            if result is None:
                logger.warning(f"Не удалось обработать изображение {image_path.name}")
                self.stats['failed'] += 1
                return False
            
            # Добавляем в векторную базу
            success = self.vector_db.add_image_embedding(
                image_id=result['id'],
                embedding=result['embedding'],
                filename=result['filename'],
                tags=result['tags'],
                metadata=result['metadata']
            )
            
            if success:
                self.stats['processed'] += 1
                logger.debug(f"Успешно обработано: {image_path.name}")
                return True
            else:
                self.stats['failed'] += 1
                logger.warning(f"Не удалось добавить в базу: {image_path.name}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка при обработке {image_path.name}: {e}")
            self.stats['failed'] += 1
            return False
    
    def process_all_images(self, batch_size: int = 10) -> Dict[str, Any]:
        """Обрабатывает все изображения в папке"""
        start_time = time.time()
        
        # Получаем список изображений
        image_files = self.get_image_files()
        self.stats['total'] = len(image_files)
        
        if not image_files:
            logger.warning("Не найдено изображений для обработки")
            return self.stats
        
        logger.info(f"Начинаем обработку {len(image_files)} изображений...")
        
        # Обрабатываем изображения с прогресс-баром
        with tqdm(total=len(image_files), desc="Обработка изображений") as pbar:
            for i, image_path in enumerate(image_files):
                try:
                    self.process_single_image(image_path)
                    pbar.update(1)
                    
                    # Показываем статистику каждые 100 изображений
                    if (i + 1) % 100 == 0:
                        logger.info(f"Обработано {i + 1}/{len(image_files)} изображений")
                        
                except KeyboardInterrupt:
                    logger.info("Обработка прервана пользователем")
                    break
                except Exception as e:
                    logger.error(f"Неожиданная ошибка: {e}")
                    continue
        
        # Финальная статистика
        end_time = time.time()
        processing_time = end_time - start_time
        
        logger.info("=" * 50)
        logger.info("СТАТИСТИКА ОБРАБОТКИ:")
        logger.info(f"Всего изображений: {self.stats['total']}")
        logger.info(f"Успешно обработано: {self.stats['processed']}")
        logger.info(f"Пропущено (уже обработаны): {self.stats['skipped']}")
        logger.info(f"Ошибок: {self.stats['failed']}")
        logger.info(f"Время обработки: {processing_time:.2f} секунд")
        logger.info(f"Скорость: {self.stats['processed'] / processing_time:.2f} изображений/сек")
        logger.info("=" * 50)
        
        return self.stats

def main():
    parser = argparse.ArgumentParser(description='Индексация изображений в векторную базу данных')
    parser.add_argument(
        '--images-path', 
        type=str, 
        default=IMAGES_BASE_PATH,
        help='Путь к папке с изображениями'
    )
    parser.add_argument(
        '--batch-size', 
        type=int, 
        default=10,
        help='Размер батча для обработки'
    )
    parser.add_argument(
        '--force-reindex', 
        action='store_true',
        help='Принудительно переиндексировать все изображения'
    )
    
    args = parser.parse_args()
    
    try:
        # Создаем индексатор
        indexer = ImageIndexer(args.images_path)
        
        # Запускаем обработку
        stats = indexer.process_all_images(args.batch_size)
        
        # Проверяем результат
        if stats['failed'] > 0:
            logger.warning(f"Обработка завершена с {stats['failed']} ошибками")
            sys.exit(1)
        else:
            logger.info("Обработка завершена успешно!")
            sys.exit(0)
            
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

