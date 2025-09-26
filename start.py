#!/usr/bin/env python3
"""
Скрипт для быстрого запуска системы рекомендаций изображений.
Проверяет зависимости и запускает необходимые сервисы.
"""

import os
import sys
import subprocess
import time
import requests
from pathlib import Path

def check_dependencies():
    """Проверка установленных зависимостей"""
    print("🔍 Проверка зависимостей...")
    
    required_packages = [
        'fastapi', 'uvicorn', 'torch', 'sentence_transformers', 
        'qdrant_client', 'Pillow', 'numpy'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Отсутствуют пакеты: {', '.join(missing_packages)}")
        print("Установите их командой: pip install -r requirements.txt")
        return False
    
    print("✅ Все зависимости установлены")
    return True

def check_qdrant():
    """Проверка доступности Qdrant"""
    print("🔍 Проверка Qdrant...")
    
    try:
        response = requests.get("http://localhost:6333/collections", timeout=5)
        if response.status_code == 200:
            print("✅ Qdrant доступен")
            return True
    except:
        pass
    
    print("❌ Qdrant недоступен")
    print("Запустите Qdrant одним из способов:")
    print("1. Docker: docker run -p 6333:6333 qdrant/qdrant")
    print("2. Локально: скачайте и запустите qdrant")
    return False

def check_images():
    """Проверка наличия изображений"""
    print("🔍 Проверка изображений...")
    
    images_path = Path("images")
    if not images_path.exists():
        print("❌ Папка images не найдена")
        return False
    
    image_files = []
    for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp']:
        image_files.extend(images_path.glob(f"*{ext}"))
        image_files.extend(images_path.glob(f"*{ext.upper()}"))
    
    if not image_files:
        print("⚠️ В папке images нет изображений")
        print("Поместите изображения в папку images/ для индексации")
        return False
    
    print(f"✅ Найдено {len(image_files)} изображений")
    return True

def run_indexing():
    """Запуск индексации изображений"""
    print("🚀 Запуск индексации изображений...")
    
    try:
        result = subprocess.run([
            sys.executable, "process_images.py"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Индексация завершена успешно")
            return True
        else:
            print(f"❌ Ошибка индексации: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Ошибка запуска индексации: {e}")
        return False

def start_api():
    """Запуск API сервера"""
    print("🚀 Запуск API сервера...")
    
    try:
        # Запускаем сервер в фоновом режиме
        process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "main:app", 
            "--host", "0.0.0.0", "--port", "8000", "--reload"
        ])
        
        # Ждем запуска сервера
        for i in range(30):
            try:
                response = requests.get("http://localhost:8000/health", timeout=2)
                if response.status_code == 200:
                    print("✅ API сервер запущен")
                    print("📖 Документация: http://localhost:8000/docs")
                    print("🔍 API: http://localhost:8000")
                    return process
            except:
                time.sleep(1)
        
        print("❌ Не удалось запустить API сервер")
        process.terminate()
        return None
        
    except Exception as e:
        print(f"❌ Ошибка запуска API: {e}")
        return None

def main():
    print("🚀 Запуск системы рекомендаций изображений")
    print("=" * 50)
    
    # Проверяем зависимости
    if not check_dependencies():
        return
    
    print()
    
    # Проверяем Qdrant
    if not check_qdrant():
        return
    
    print()
    
    # Проверяем изображения
    has_images = check_images()
    
    print()
    
    # Если есть изображения, предлагаем индексацию
    if has_images:
        response = input("Запустить индексацию изображений? (y/n): ").lower()
        if response in ['y', 'yes', 'да', 'д']:
            if not run_indexing():
                return
        print()
    
    # Запускаем API
    api_process = start_api()
    if not api_process:
        return
    
    print()
    print("🎉 Система запущена!")
    print("Для остановки нажмите Ctrl+C")
    
    try:
        # Ждем завершения процесса
        api_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Остановка сервера...")
        api_process.terminate()
        print("✅ Сервер остановлен")

if __name__ == "__main__":
    main()

