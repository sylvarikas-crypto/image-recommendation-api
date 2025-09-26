#!/usr/bin/env python3
"""
Примеры использования API системы рекомендаций изображений.
"""

import requests
import json
import time
from typing import List, Dict, Any

class ImageRecommendationClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def get_stats(self) -> Dict[str, Any]:
        """Получение статистики системы"""
        response = self.session.get(f"{self.base_url}/stats")
        response.raise_for_status()
        return response.json()
    
    def recommend_similar(self, image_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Рекомендация похожих изображений"""
        response = self.session.get(
            f"{self.base_url}/recommend/{image_id}",
            params={"limit": limit}
        )
        response.raise_for_status()
        return response.json()["results"]
    
    def search_by_element(
        self, 
        image_id: str, 
        x: int, 
        y: int, 
        width: int, 
        height: int,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Поиск по элементу изображения"""
        payload = {
            "image_id": image_id,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "limit": limit
        }
        response = self.session.post(
            f"{self.base_url}/search-by-element",
            json=payload
        )
        response.raise_for_status()
        return response.json()["results"]
    
    def get_image_info(self, image_id: str) -> Dict[str, Any]:
        """Получение информации об изображении"""
        response = self.session.get(f"{self.base_url}/image/{image_id}")
        response.raise_for_status()
        return response.json()

def example_basic_usage():
    """Базовый пример использования"""
    print("🔍 Базовый пример использования API")
    print("=" * 50)
    
    client = ImageRecommendationClient()
    
    try:
        # Получаем статистику
        stats = client.get_stats()
        print(f"📊 В системе {stats['vectors_count']} изображений")
        
        # Предполагаем, что у нас есть изображение с ID
        # В реальном использовании ID получается после индексации
        test_image_id = "example_image_id"
        
        # Получаем информацию об изображении
        try:
            image_info = client.get_image_info(test_image_id)
            print(f"📋 Изображение: {image_info['filename']}")
            print(f"🏷️ Теги: {', '.join(image_info['tags'])}")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print(f"⚠️ Изображение {test_image_id} не найдено")
                print("Сначала запустите индексацию: python process_images.py")
                return
        
        # Рекомендация похожих изображений
        print("\n🔍 Поиск похожих изображений...")
        similar_images = client.recommend_similar(test_image_id, limit=5)
        
        for i, img in enumerate(similar_images, 1):
            print(f"  {i}. {img['filename']} (теги: {', '.join(img['tags'])})")
        
        # Поиск по элементу
        print("\n🔍 Поиск по элементу (область 100x100 в центре)...")
        element_results = client.search_by_element(
            image_id=test_image_id,
            x=100, y=100, width=200, height=200,
            limit=3
        )
        
        for i, img in enumerate(element_results, 1):
            print(f"  {i}. {img['filename']} (теги: {', '.join(img['tags'])})")
            
    except requests.exceptions.ConnectionError:
        print("❌ Не удается подключиться к API серверу")
        print("Убедитесь, что сервер запущен: python main.py")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def example_batch_processing():
    """Пример пакетной обработки"""
    print("\n🔄 Пример пакетной обработки")
    print("=" * 50)
    
    client = ImageRecommendationClient()
    
    # Список изображений для обработки
    image_ids = ["img1", "img2", "img3"]  # Замените на реальные ID
    
    results = {}
    
    for image_id in image_ids:
        try:
            print(f"Обработка {image_id}...")
            
            # Получаем похожие изображения
            similar = client.recommend_similar(image_id, limit=3)
            
            # Поиск по элементу (левый верхний угол)
            element_search = client.search_by_element(
                image_id=image_id,
                x=0, y=0, width=100, height=100,
                limit=2
            )
            
            results[image_id] = {
                "similar": [img["filename"] for img in similar],
                "elements": [img["filename"] for img in element_search]
            }
            
            print(f"  ✅ Найдено {len(similar)} похожих, {len(element_search)} по элементу")
            
        except Exception as e:
            print(f"  ❌ Ошибка для {image_id}: {e}")
            results[image_id] = {"error": str(e)}
    
    # Сохраняем результаты
    with open("batch_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print("📄 Результаты сохранены в batch_results.json")

def example_performance_test():
    """Тест производительности"""
    print("\n⚡ Тест производительности")
    print("=" * 50)
    
    client = ImageRecommendationClient()
    
    # Тестовые запросы
    test_requests = [
        {"type": "recommend", "image_id": "test1", "limit": 10},
        {"type": "recommend", "image_id": "test2", "limit": 5},
        {"type": "element", "image_id": "test3", "x": 50, "y": 50, "width": 100, "height": 100},
    ]
    
    total_time = 0
    successful_requests = 0
    
    for i, req in enumerate(test_requests, 1):
        start_time = time.time()
        
        try:
            if req["type"] == "recommend":
                client.recommend_similar(req["image_id"], req["limit"])
            elif req["type"] == "element":
                client.search_by_element(
                    req["image_id"], 
                    req["x"], req["y"], 
                    req["width"], req["height"]
                )
            
            end_time = time.time()
            request_time = end_time - start_time
            total_time += request_time
            successful_requests += 1
            
            print(f"Запрос {i}: {request_time:.3f}s")
            
        except Exception as e:
            print(f"Запрос {i}: ❌ {e}")
    
    if successful_requests > 0:
        avg_time = total_time / successful_requests
        print(f"\n📊 Среднее время ответа: {avg_time:.3f}s")
        print(f"📊 Успешных запросов: {successful_requests}/{len(test_requests)}")

def example_integration_with_frontend():
    """Пример интеграции с фронтендом"""
    print("\n🌐 Пример интеграции с фронтендом")
    print("=" * 50)
    
    # Симуляция данных от фронтенда
    frontend_data = {
        "selected_image": "user_selected_image.jpg",
        "crop_coordinates": {
            "x": 150,
            "y": 200,
            "width": 300,
            "height": 250
        },
        "user_preferences": {
            "max_results": 8,
            "include_tags": True
        }
    }
    
    client = ImageRecommendationClient()
    
    try:
        # Получаем ID изображения (в реальном приложении это делается по-другому)
        image_id = "example_id"  # Замените на реальную логику
        
        # Рекомендации для выбранного изображения
        recommendations = client.recommend_similar(
            image_id, 
            limit=frontend_data["user_preferences"]["max_results"]
        )
        
        # Поиск по выбранной области
        crop = frontend_data["crop_coordinates"]
        element_search = client.search_by_element(
            image_id=image_id,
            x=crop["x"],
            y=crop["y"],
            width=crop["width"],
            height=crop["height"],
            limit=frontend_data["user_preferences"]["max_results"]
        )
        
        # Формируем ответ для фронтенда
        response = {
            "recommendations": [
                {
                    "id": img["id"],
                    "filename": img["filename"],
                    "url": img["url"],
                    "tags": img["tags"],
                    "similarity_score": 0.95  # В реальном API это должно быть в ответе
                }
                for img in recommendations
            ],
            "element_search": [
                {
                    "id": img["id"],
                    "filename": img["filename"],
                    "url": img["url"],
                    "tags": img["tags"],
                    "similarity_score": 0.88
                }
                for img in element_search
            ],
            "metadata": {
                "total_recommendations": len(recommendations),
                "total_element_results": len(element_search),
                "processing_time": "< 100ms"
            }
        }
        
        print("📤 Ответ для фронтенда:")
        print(json.dumps(response, ensure_ascii=False, indent=2))
        
    except Exception as e:
        print(f"❌ Ошибка интеграции: {e}")

def main():
    """Запуск всех примеров"""
    print("🚀 Примеры использования системы рекомендаций изображений")
    print("=" * 60)
    
    # Базовый пример
    example_basic_usage()
    
    # Пакетная обработка
    example_batch_processing()
    
    # Тест производительности
    example_performance_test()
    
    # Интеграция с фронтендом
    example_integration_with_frontend()
    
    print("\n✅ Все примеры выполнены!")
    print("📖 Для более подробной информации см. README.md")

if __name__ == "__main__":
    main()

