# Система рекомендаций изображений

Система для поиска похожих изображений и поиска по элементам на основе векторных представлений (эмбеддингов) с использованием модели CLIP и векторной базы данных Qdrant.

## 🚀 Возможности

- **Рекомендация похожих изображений**: Поиск изображений, похожих на выбранное, на основе визуального сходства
- **Поиск по элементу**: Выбор области на изображении и поиск других картинок с похожими элементами
- **Масштабируемость**: Поддержка базы из 10,000+ изображений с возможностью расширения
- **REST API**: Простой и быстрый API на FastAPI
- **Автоматическая индексация**: Скрипт для обработки новых изображений

## 🛠 Технологический стек

- **Python 3.8+**
- **FastAPI** - веб-фреймворк для API
- **CLIP (sentence-transformers)** - модель для генерации векторных представлений
- **Qdrant** - векторная база данных
- **Pillow** - обработка изображений
- **PyTorch** - машинное обучение

## 📋 Установка

### 1. Клонирование и установка зависимостей

```bash
# Установка зависимостей
pip install -r requirements.txt
```

### 2. Установка и запуск Qdrant

#### Вариант A: Docker (рекомендуется)
```bash
# Запуск Qdrant в Docker
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

#### Вариант B: Локальная установка
```bash
# Скачивание и запуск Qdrant
wget https://github.com/qdrant/qdrant/releases/latest/download/qdrant
chmod +x qdrant
./qdrant
```

### 3. Подготовка изображений

Создайте папку для изображений и поместите туда ваши файлы:

```bash
mkdir images
# Поместите ваши изображения в папку images/
```

## 🚀 Запуск

### 1. Индексация изображений

Перед первым запуском API необходимо проиндексировать изображения:

```bash
# Базовая индексация
python process_images.py

# Индексация с параметрами
python process_images.py --images-path ./images --batch-size 20

# Принудительная переиндексация
python process_images.py --force-reindex
```

### 2. Запуск API сервера

```bash
# Запуск сервера
python main.py

# Или с uvicorn напрямую
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API будет доступен по адресу: http://localhost:8000

## 📚 API Документация

После запуска сервера документация API доступна по адресам:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Основные эндпоинты

#### 1. Рекомендация похожих изображений
```http
GET /recommend/{image_id}?limit=10&include_tags=true
```

**Параметры:**
- `image_id` - ID изображения для поиска похожих
- `limit` - количество результатов (1-20)
- `include_tags` - учитывать теги при поиске

**Пример ответа:**
```json
{
  "results": [
    {
      "id": "abc123",
      "filename": "similar_image.jpg",
      "url": "http://localhost:8000/static/images/similar_image.jpg",
      "tags": ["nature", "landscape"],
      "metadata": {...}
    }
  ],
  "total_found": 5,
  "search_type": "recommend"
}
```

#### 2. Поиск по элементу
```http
POST /search-by-element
Content-Type: application/json

{
  "image_id": "abc123",
  "x": 100,
  "y": 150,
  "width": 200,
  "height": 200,
  "limit": 10
}
```

**Параметры:**
- `image_id` - ID исходного изображения
- `x, y` - координаты левого верхнего угла области
- `width, height` - размеры области
- `limit` - количество результатов

#### 3. Получение информации об изображении
```http
GET /image/{image_id}
```

#### 4. Статистика системы
```http
GET /stats
```

#### 5. Проверка состояния
```http
GET /health
```

## 🔧 Конфигурация

Настройки системы находятся в файле `config.py`:

```python
# Qdrant Configuration
QDRANT_HOST = "localhost"
QDRANT_PORT = 6333
QDRANT_COLLECTION_NAME = "image_embeddings"

# API Configuration
API_HOST = "0.0.0.0"
API_PORT = 8000

# Image Storage
IMAGES_BASE_PATH = "./images"
IMAGES_URL_BASE = "http://localhost:8000/static/images"

# Model Configuration
CLIP_MODEL_NAME = "clip-ViT-B-32"
EMBEDDING_DIMENSION = 512
MAX_RESULTS = 20
```

## 📁 Структура проекта

```
├── main.py                 # FastAPI приложение
├── process_images.py       # Скрипт индексации изображений
├── image_processor.py      # Обработка изображений и генерация эмбеддингов
├── vector_db.py           # Работа с векторной базой данных
├── models.py              # Pydantic модели данных
├── config.py              # Конфигурация системы
├── requirements.txt       # Зависимости Python
├── README.md              # Документация
└── images/                # Папка с изображениями
    ├── image1.jpg
    ├── image2.png
    └── ...
```

## 🔍 Примеры использования

### Python клиент

```python
import requests

# Рекомендация похожих изображений
response = requests.get("http://localhost:8000/recommend/abc123?limit=5")
similar_images = response.json()

# Поиск по элементу
search_data = {
    "image_id": "abc123",
    "x": 100,
    "y": 150,
    "width": 200,
    "height": 200,
    "limit": 10
}
response = requests.post("http://localhost:8000/search-by-element", json=search_data)
element_results = response.json()
```

### cURL примеры

```bash
# Рекомендация похожих
curl "http://localhost:8000/recommend/abc123?limit=5"

# Поиск по элементу
curl -X POST "http://localhost:8000/search-by-element" \
  -H "Content-Type: application/json" \
  -d '{
    "image_id": "abc123",
    "x": 100,
    "y": 150,
    "width": 200,
    "height": 200,
    "limit": 10
  }'

# Статистика
curl "http://localhost:8000/stats"
```

## 🚀 Производительность

- **Индексация**: ~2-5 изображений/сек (зависит от GPU)
- **Поиск**: <100ms для базы 10,000 изображений
- **Память**: ~2-4GB RAM для модели CLIP
- **Диск**: ~50MB на 1000 изображений (векторы)

## 🔧 Разработка

### Добавление новых изображений

1. Поместите новые изображения в папку `images/`
2. Запустите индексацию:
   ```bash
   python process_images.py
   ```

### Модификация тегов

По умолчанию теги извлекаются из имени файла. Для более сложной логики извлечения тегов модифицируйте метод `extract_tags_from_filename` в `image_processor.py`.

### Изменение модели

Для использования другой модели CLIP измените `CLIP_MODEL_NAME` в `config.py`:

```python
CLIP_MODEL_NAME = "clip-ViT-L-14"  # Более точная, но медленная модель
```

## 🐛 Устранение неполадок

### Ошибка подключения к Qdrant
```bash
# Проверьте, что Qdrant запущен
curl http://localhost:6333/collections
```

### Ошибка загрузки модели CLIP
```bash
# Очистите кэш модели
rm -rf ~/.cache/torch/sentence_transformers/
```

### Недостаточно памяти
- Уменьшите `batch_size` в `process_images.py`
- Используйте CPU вместо GPU (автоматически определяется)

## 📈 Масштабирование

Для больших объемов данных:

1. **Горизонтальное масштабирование**: Запустите несколько экземпляров API
2. **Кластеризация Qdrant**: Настройте кластер Qdrant
3. **Кэширование**: Добавьте Redis для кэширования результатов
4. **Асинхронная обработка**: Используйте Celery для фоновой индексации

## 📄 Лицензия

MIT License

## 🤝 Поддержка

При возникновении проблем:
1. Проверьте логи в `indexing.log`
2. Убедитесь, что все зависимости установлены
3. Проверьте доступность Qdrant
4. Создайте issue с описанием проблемы

