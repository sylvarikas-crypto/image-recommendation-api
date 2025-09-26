# 🚀 Быстрый старт

## Простой способ (без Docker)

### 1. Установка зависимостей

```bash
pip install -r simple_requirements.txt
```

### 2. Добавление изображений

Поместите ваши изображения в папку `images/`:

```bash
# Создайте папку если её нет
mkdir images

# Поместите изображения
cp your_images/*.jpg images/
cp your_images/*.png images/
```

### 3. Запуск системы

```bash
python simple_start.py
```

Система автоматически:
- Проиндексирует все изображения
- Запустит API сервер
- Откроет документацию по адресу: http://localhost:8000/docs

## Полный способ (с Docker)

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Запуск Qdrant

```bash
# Docker (рекомендуется)
docker run -p 6333:6333 qdrant/qdrant

# Или используйте docker-compose
docker-compose up qdrant
```

### 3. Добавление изображений

Поместите ваши изображения в папку `images/`:

```bash
# Пример
cp your_images/*.jpg images/
```

### 4. Индексация изображений

```bash
python process_images.py
```

### 5. Запуск API

```bash
python main.py
```

### 6. Тестирование

Откройте в браузере: http://localhost:8000/docs

Или запустите тесты:
```bash
python test_api.py
```

## 🎯 Основные команды

```bash
# Полный запуск с проверками
python start.py

# Только индексация
python process_images.py

# Только API
python main.py

# Тестирование
python test_api.py

# Примеры использования
python examples.py
```

## 📊 API эндпоинты

- `GET /recommend/{image_id}` - Рекомендация похожих
- `POST /search-by-element` - Поиск по элементу
- `GET /stats` - Статистика системы
- `GET /health` - Проверка состояния

## 🔧 Настройка

Измените параметры в `config.py`:

```python
# Количество результатов по умолчанию
MAX_RESULTS = 20

# Путь к изображениям
IMAGES_BASE_PATH = "./images"

# URL для доступа к изображениям
IMAGES_URL_BASE = "http://localhost:8000/static/images"
```

## 🐛 Устранение проблем

### Qdrant недоступен
```bash
# Проверьте статус
curl http://localhost:6333/collections
```

### Нет изображений
```bash
# Проверьте папку
ls images/
```

### Ошибки индексации
```bash
# Проверьте логи
tail -f indexing.log
```

## 📈 Производительность

- **Индексация**: ~2-5 изображений/сек
- **Поиск**: <100ms для 10,000 изображений
- **Память**: ~2-4GB RAM

## 🎉 Готово!

Ваша система рекомендаций изображений готова к работе!

