from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from enum import Enum


class MediaTypeEnum(str, Enum):
    IMAGE = "image"
    VIDEO = "video"


# Category Schemas
class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CategoryWithSubcategories(CategoryResponse):
    subcategories: list["SubcategoryResponse"] = []


# Subcategory Schemas
class SubcategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class SubcategoryCreate(SubcategoryBase):
    category_id: int


class SubcategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None


class SubcategoryResponse(SubcategoryBase):
    id: int
    category_id: int
    created_at: datetime
    category: Optional[CategoryResponse] = None
    
    model_config = ConfigDict(from_attributes=True)


# Media Item Schemas
class MediaItemBase(BaseModel):
    model_name: str = Field(..., min_length=1, max_length=200)
    title: Optional[str] = Field(None, max_length=300)
    description: Optional[str] = None
    category_id: Optional[int] = None
    subcategory_id: Optional[int] = None


class MediaItemCreate(MediaItemBase):
    pass


class MediaItemUpdate(BaseModel):
    model_name: Optional[str] = Field(None, min_length=1, max_length=200)
    title: Optional[str] = Field(None, max_length=300)
    description: Optional[str] = None
    category_id: Optional[int] = None
    subcategory_id: Optional[int] = None


class MediaItemResponse(MediaItemBase):
    id: int
    file_path: str
    thumbnail_path: Optional[str] = None
    media_type: MediaTypeEnum
    file_size: Optional[int] = None
    duration: Optional[float] = None
    upload_date: datetime
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None
    subcategory: Optional[SubcategoryResponse] = None
    
    model_config = ConfigDict(from_attributes=True)


# Upload response schema
class MediaUploadResponse(MediaItemResponse):
    url: str
    thumbnail_url: Optional[str] = None


# Query schemas for filtering
class MediaFilter(BaseModel):
    model_name: Optional[str] = None
    category_id: Optional[int] = None
    subcategory_id: Optional[int] = None
    media_type: Optional[MediaTypeEnum] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
