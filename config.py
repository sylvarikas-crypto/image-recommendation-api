import os
from dotenv import load_dotenv

load_dotenv()

# Qdrant Configuration
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_COLLECTION_NAME = os.getenv("QDRANT_COLLECTION_NAME", "image_embeddings")

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Image Storage
IMAGES_BASE_PATH = os.getenv("IMAGES_BASE_PATH", "./images")
IMAGES_URL_BASE = os.getenv("IMAGES_URL_BASE", "http://localhost:8000/static/images")

# Model Configuration
CLIP_MODEL_NAME = "clip-ViT-B-32"
EMBEDDING_DIMENSION = 512
MAX_RESULTS = 20

