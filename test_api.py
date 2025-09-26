#!/usr/bin/env python3
"""
Скрипт для тестирования API системы рекомендаций изображений.
"""

import requests
import json
import time
from typing import Dict, Any

class APITester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def test_health(self) -> bool:
        """Тест проверки состояния сервиса"""
        print("🔍 Тестирование health check...")
        try:
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Сервис работает: {data['status']}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            return False
    
    def test_stats(self) -> Dict[str, Any]:
        """Тест получения статистики"""
        print("📊 Получение статистики...")
        try:
            response = self.session.get(f"{self.base_url}/stats")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Статистика: {data['vectors_count']} векторов в базе")
                return data
            else:
                print(f"❌ Ошибка получения статистики: {response.status_code}")
                return {}
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return {}
    
    def test_recommend(self, image_id: str, limit: int = 5) -> bool:
        """Тест рекомендации похожих изображений"""
        print(f"🔍 Тестирование рекомендаций для изображения {image_id}...")
        try:
            response = self.session.get(
                f"{self.base_url}/recommend/{image_id}",
                params={"limit": limit}
            )
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Найдено {data['total_found']} похожих изображений")
                for i, result in enumerate(data['results'][:3], 1):
                    print(f"  {i}. {result['filename']} (теги: {', '.join(result['tags'])})")
                return True
            elif response.status_code == 404:
                print(f"⚠️ Изображение {image_id} не найдено в базе")
                return False
            else:
                print(f"❌ Ошибка рекомендаций: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False
    
    def test_element_search(self, image_id: str, x: int = 100, y: int = 100, 
                          width: int = 200, height: int = 200) -> bool:
        """Тест поиска по элементу"""
        print(f"🔍 Тестирование поиска по элементу для изображения {image_id}...")
        try:
            payload = {
                "image_id": image_id,
                "x": x,
                "y": y,
                "width": width,
                "height": height,
                "limit": 5
            }
            response = self.session.post(
                f"{self.base_url}/search-by-element",
                json=payload
            )
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Найдено {data['total_found']} изображений с похожими элементами")
                for i, result in enumerate(data['results'][:3], 1):
                    print(f"  {i}. {result['filename']} (теги: {', '.join(result['tags'])})")
                return True
            elif response.status_code == 404:
                print(f"⚠️ Изображение {image_id} не найдено в базе")
                return False
            else:
                print(f"❌ Ошибка поиска по элементу: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False
    
    def test_image_info(self, image_id: str) -> bool:
        """Тест получения информации об изображении"""
        print(f"📋 Получение информации об изображении {image_id}...")
        try:
            response = self.session.get(f"{self.base_url}/image/{image_id}")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Изображение: {data['filename']}")
                print(f"   Теги: {', '.join(data['tags'])}")
                print(f"   URL: {data['url']}")
                return True
            elif response.status_code == 404:
                print(f"⚠️ Изображение {image_id} не найдено")
                return False
            else:
                print(f"❌ Ошибка получения информации: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False
    
    def run_all_tests(self, test_image_id: str = None):
        """Запуск всех тестов"""
        print("🚀 Запуск тестов API...")
        print("=" * 50)
        
        # Тест 1: Health check
        if not self.test_health():
            print("❌ Сервис недоступен, прерываем тесты")
            return
        
        print()
        
        # Тест 2: Статистика
        stats = self.test_stats()
        if not stats or stats.get('vectors_count', 0) == 0:
            print("⚠️ База данных пуста. Сначала запустите индексацию изображений:")
            print("   python process_images.py")
            return
        
        print()
        
        # Если не указан test_image_id, попробуем найти любой доступный
        if not test_image_id:
            print("🔍 Поиск доступного изображения для тестов...")
            # Здесь можно добавить логику поиска первого доступного изображения
            # Пока используем заглушку
            test_image_id = "test_image_id"
        
        # Тест 3: Информация об изображении
        self.test_image_info(test_image_id)
        print()
        
        # Тест 4: Рекомендации
        self.test_recommend(test_image_id)
        print()
        
        # Тест 5: Поиск по элементу
        self.test_element_search(test_image_id)
        print()
        
        print("=" * 50)
        print("✅ Тестирование завершено!")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Тестирование API системы рекомендаций изображений')
    parser.add_argument('--url', default='http://localhost:8000', help='URL API сервера')
    parser.add_argument('--image-id', help='ID изображения для тестирования')
    
    args = parser.parse_args()
    
    tester = APITester(args.url)
    tester.run_all_tests(args.image_id)

if __name__ == "__main__":
    main()

