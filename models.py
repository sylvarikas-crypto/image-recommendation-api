from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from enum import Enum

class SearchType(str, Enum):
    RECOMMEND = "recommend"
    ELEMENT = "element"

class ImageInfo(BaseModel):
    id: str
    filename: str
    url: str
    tags: List[str]
    metadata: Optional[Dict[str, Any]] = None

class SearchRequest(BaseModel):
    image_id: str
    limit: Optional[int] = 10
    include_tags: Optional[bool] = True

class ElementSearchRequest(BaseModel):
    image_id: str
    x: int
    y: int
    width: int
    height: int
    limit: Optional[int] = 10

class SearchResponse(BaseModel):
    results: List[ImageInfo]
    total_found: int
    search_type: SearchType
    query_info: Optional[Dict[str, Any]] = None

class IndexingStatus(BaseModel):
    total_images: int
    processed: int
    failed: int
    status: str
    current_file: Optional[str] = None

