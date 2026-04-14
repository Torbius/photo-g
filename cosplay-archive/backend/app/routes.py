from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
import os
import shutil
import uuid
from datetime import datetime
from PIL import Image

from app.database import get_db
from app import crud
from app.schemas import (
    CategoryCreate, CategoryResponse, CategoryUpdate, CategoryWithSubcategories,
    SubcategoryCreate, SubcategoryResponse, SubcategoryUpdate,
    MediaItemResponse, MediaItemCreate, MediaItemUpdate, MediaUploadResponse, MediaFilter, MediaTypeEnum
)
from app.models import MediaType


router = APIRouter()

# Configuration
UPLOAD_DIR = "uploads"
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm"}
THUMBNAIL_SIZE = (400, 600)  # Max size for thumbnails


def ensure_upload_dirs():
    """Ensure upload directories exist"""
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "images"), exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "videos"), exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "thumbnails"), exist_ok=True)


def generate_thumbnail(video_path: str, thumbnail_path: str):
    """Generate thumbnail from video using PIL (first frame extraction would need ffmpeg)"""
    # For now, create a placeholder thumbnail
    # In production, you'd use ffmpeg to extract a frame
    img = Image.new('RGB', (400, 600), color=(30, 30, 30))
    img.save(thumbnail_path, 'JPEG')


# Category endpoints
@router.get("/categories", response_model=List[CategoryResponse])
async def list_categories(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get all categories"""
    categories = await crud.get_categories(db, skip=skip, limit=limit)
    return categories


@router.get("/categories/{category_id}", response_model=CategoryWithSubcategories)
async def get_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific category with its subcategories"""
    category = await crud.get_category_by_id(db, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(
    category: CategoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new category"""
    # Check if category already exists
    existing = await db.execute(
        crud.select(crud.Category).where(crud.Category.name == category.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Category already exists")
    
    return await crud.create_category(db, category)


@router.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    category_update: CategoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a category"""
    updated = await crud.update_category(db, category_id, category_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Category not found")
    return updated


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a category"""
    success = await crud.delete_category(db, category_id)
    if not success:
        raise HTTPException(status_code=404, detail="Category not found")


# Subcategory endpoints
@router.get("/subcategories", response_model=List[SubcategoryResponse])
async def list_subcategories(
    category_id: Optional[int] = Query(None, ge=1),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get all subcategories, optionally filtered by category"""
    return await crud.get_subcategories(db, category_id=category_id, skip=skip, limit=limit)


@router.get("/subcategories/{subcategory_id}", response_model=SubcategoryResponse)
async def get_subcategory(subcategory_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific subcategory"""
    subcategory = await crud.get_subcategory_by_id(db, subcategory_id)
    if not subcategory:
        raise HTTPException(status_code=404, detail="Subcategory not found")
    return subcategory


@router.post("/subcategories", response_model=SubcategoryResponse, status_code=201)
async def create_subcategory(
    subcategory: SubcategoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new subcategory"""
    try:
        return await crud.create_subcategory(db, subcategory)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/subcategories/{subcategory_id}", response_model=SubcategoryResponse)
async def update_subcategory(
    subcategory_id: int,
    subcategory_update: SubcategoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a subcategory"""
    updated = await crud.update_subcategory(db, subcategory_id, subcategory_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Subcategory not found")
    return updated


@router.delete("/subcategories/{subcategory_id}", status_code=204)
async def delete_subcategory(subcategory_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a subcategory"""
    success = await crud.delete_subcategory(db, subcategory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Subcategory not found")


# Media endpoints
@router.get("/media", response_model=List[MediaItemResponse])
async def list_media(
    model_name: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None, ge=1),
    subcategory_id: Optional[int] = Query(None, ge=1),
    media_type: Optional[MediaTypeEnum] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get media items with filtering and pagination"""
    filter_params = MediaFilter(
        model_name=model_name,
        category_id=category_id,
        subcategory_id=subcategory_id,
        media_type=media_type,
        page=page,
        page_size=page_size
    )
    items, total = await crud.get_media_items(db, filter_params)
    
    # Convert to response format with URLs
    result = []
    for item in items:
        item_dict = {
            **item.__dict__,
            'url': f"/static/{item.file_path}",
            'thumbnail_url': f"/static/{item.thumbnail_path}" if item.thumbnail_path else None,
            '_sa_instance_state': None  # Remove SQLAlchemy state
        }
        # Remove private attributes
        item_dict = {k: v for k, v in item_dict.items() if not k.startswith('_')}
        result.append(item_dict)
    
    return result


@router.get("/media/{media_id}", response_model=MediaItemResponse)
async def get_media(media_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific media item"""
    media = await crud.get_media_item_by_id(db, media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media not found")
    
    return {
        **media.__dict__,
        'url': f"/static/{media.file_path}",
        'thumbnail_url': f"/static/{media.thumbnail_path}" if media.thumbnail_path else None,
    }


@router.post("/media/upload", response_model=MediaUploadResponse, status_code=201)
async def upload_media(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    model_name: str = Form(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    category_id: Optional[int] = Form(None),
    subcategory_id: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Upload a new media file (image or video)"""
    ensure_upload_dirs()
    
    # Validate file extension
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext in ALLOWED_IMAGE_EXTENSIONS:
        media_type = MediaType.IMAGE
        upload_subdir = "images"
    elif file_ext in ALLOWED_VIDEO_EXTENSIONS:
        media_type = MediaType.VIDEO
        upload_subdir = "videos"
    else:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type. Allowed: {ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS}"
        )
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y-%m-%d")
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    
    # Create date-based directory structure
    upload_path = os.path.join(UPLOAD_DIR, upload_subdir, timestamp)
    os.makedirs(upload_path, exist_ok=True)
    
    # Save file
    file_location = os.path.join(upload_path, unique_filename)
    relative_path = os.path.join(upload_subdir, timestamp, unique_filename)
    
    try:
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # Get file size
    file_size = os.path.getsize(file_location)
    
    # Generate thumbnail for videos
    thumbnail_path = None
    if media_type == MediaType.VIDEO:
        thumbnail_filename = f"{uuid.uuid4()}.jpg"
        thumbnail_location = os.path.join(UPLOAD_DIR, "thumbnails", timestamp, thumbnail_filename)
        os.makedirs(os.path.dirname(thumbnail_location), exist_ok=True)
        
        # Generate thumbnail (placeholder for now)
        generate_thumbnail(file_location, thumbnail_location)
        thumbnail_path = os.path.join("thumbnails", timestamp, thumbnail_filename)
    
    # Validate category/subcategory
    if category_id:
        category = await crud.get_category_by_id(db, category_id)
        if not category:
            raise HTTPException(status_code=400, detail="Category not found")
    
    if subcategory_id:
        subcategory = await crud.get_subcategory_by_id(db, subcategory_id)
        if not subcategory:
            raise HTTPException(status_code=400, detail="Subcategory not found")
        # Ensure subcategory belongs to the specified category
        if category_id and subcategory.category_id != category_id:
            raise HTTPException(status_code=400, detail="Subcategory does not belong to the specified category")
    
    # Create database record
    media_data = {
        "model_name": model_name,
        "title": title,
        "description": description,
        "file_path": relative_path,
        "thumbnail_path": thumbnail_path,
        "media_type": media_type,
        "file_size": file_size,
        "category_id": category_id,
        "subcategory_id": subcategory_id,
    }
    
    media_item = await crud.create_media_item(db, media_data)
    
    return {
        **media_item.__dict__,
        'url': f"/static/{relative_path}",
        'thumbnail_url': f"/static/{thumbnail_path}" if thumbnail_path else None,
    }


@router.put("/media/{media_id}", response_model=MediaItemResponse)
async def update_media(
    media_id: int,
    media_update: MediaItemUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update media metadata"""
    updated = await crud.update_media_item(db, media_id, media_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Media not found")
    return updated


@router.delete("/media/{media_id}", status_code=204)
async def delete_media(media_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a media item and its files"""
    success = await crud.delete_media_item(db, media_id)
    if not success:
        raise HTTPException(status_code=404, detail="Media not found")
