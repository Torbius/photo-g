from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func, or_
from typing import Optional, List, Tuple
import os
from datetime import datetime

from app.models import Base, Category, Subcategory, MediaItem, MediaType
from app.schemas import CategoryCreate, CategoryUpdate, SubcategoryCreate, SubcategoryUpdate, MediaItemCreate, MediaItemUpdate, MediaFilter


class Database:
    def __init__(self, database_url: str = "sqlite+aiosqlite:///./cosplay_archive.db"):
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session_maker = async_sessionmaker(
            self.engine, 
            class_=AsyncSession, 
            expire_on_commit=False
        )
    
    async def init_db(self):
        """Initialize database tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def get_session(self) -> AsyncSession:
        """Get database session"""
        async with self.async_session_maker() as session:
            yield session


# Category CRUD Operations
async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[Category]:
    result = await db.execute(select(Category).offset(skip).limit(limit))
    return list(result.scalars().all())


async def get_category_by_id(db: AsyncSession, category_id: int) -> Optional[Category]:
    result = await db.execute(
        select(Category)
        .options(selectinload(Category.subcategories))
        .where(Category.id == category_id)
    )
    return result.scalar_one_or_none()


async def create_category(db: AsyncSession, category: CategoryCreate) -> Category:
    db_category = Category(**category.model_dump())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    return db_category


async def update_category(db: AsyncSession, category_id: int, category_update: CategoryUpdate) -> Optional[Category]:
    db_category = await get_category_by_id(db, category_id)
    if not db_category:
        return None
    
    update_data = category_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_category, field, value)
    
    await db.commit()
    await db.refresh(db_category)
    return db_category


async def delete_category(db: AsyncSession, category_id: int) -> bool:
    db_category = await get_category_by_id(db, category_id)
    if not db_category:
        return False
    
    await db.delete(db_category)
    await db.commit()
    return True


# Subcategory CRUD Operations
async def get_subcategories(db: AsyncSession, category_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> List[Subcategory]:
    query = select(Subcategory).options(selectinload(Subcategory.category))
    if category_id:
        query = query.where(Subcategory.category_id == category_id)
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_subcategory_by_id(db: AsyncSession, subcategory_id: int) -> Optional[Subcategory]:
    result = await db.execute(
        select(Subcategory)
        .options(selectinload(Subcategory.category))
        .where(Subcategory.id == subcategory_id)
    )
    return result.scalar_one_or_none()


async def create_subcategory(db: AsyncSession, subcategory: SubcategoryCreate) -> Subcategory:
    # Check if subcategory with same name exists in the category
    existing = await db.execute(
        select(Subcategory).where(
            Subcategory.name == subcategory.name,
            Subcategory.category_id == subcategory.category_id
        )
    )
    if existing.scalar_one_or_none():
        raise ValueError(f"Subcategory '{subcategory.name}' already exists in this category")
    
    db_subcategory = Subcategory(**subcategory.model_dump())
    db.add(db_subcategory)
    await db.commit()
    await db.refresh(db_subcategory)
    return db_subcategory


async def update_subcategory(db: AsyncSession, subcategory_id: int, subcategory_update: SubcategoryUpdate) -> Optional[Subcategory]:
    db_subcategory = await get_subcategory_by_id(db, subcategory_id)
    if not db_subcategory:
        return None
    
    update_data = subcategory_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_subcategory, field, value)
    
    await db.commit()
    await db.refresh(db_subcategory)
    return db_subcategory


async def delete_subcategory(db: AsyncSession, subcategory_id: int) -> bool:
    db_subcategory = await get_subcategory_by_id(db, subcategory_id)
    if not db_subcategory:
        return False
    
    await db.delete(db_subcategory)
    await db.commit()
    return True


# Media Item CRUD Operations
async def get_media_items(
    db: AsyncSession, 
    filter_params: MediaFilter
) -> Tuple[List[MediaItem], int]:
    """Get media items with filtering and pagination"""
    query = select(MediaItem).options(
        selectinload(MediaItem.category),
        selectinload(MediaItem.subcategory)
    )
    
    # Apply filters
    if filter_params.model_name:
        query = query.where(MediaItem.model_name.ilike(f"%{filter_params.model_name}%"))
    
    if filter_params.category_id:
        query = query.where(MediaItem.category_id == filter_params.category_id)
    
    if filter_params.subcategory_id:
        query = query.where(MediaItem.subcategory_id == filter_params.subcategory_id)
    
    if filter_params.media_type:
        query = query.where(MediaItem.media_type == filter_params.media_type)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    offset = (filter_params.page - 1) * filter_params.page_size
    query = query.order_by(MediaItem.upload_date.desc()).offset(offset).limit(filter_params.page_size)
    
    result = await db.execute(query)
    items = list(result.scalars().all())
    
    return items, total


async def get_media_item_by_id(db: AsyncSession, media_id: int) -> Optional[MediaItem]:
    result = await db.execute(
        select(MediaItem)
        .options(selectinload(MediaItem.category), selectinload(MediaItem.subcategory))
        .where(MediaItem.id == media_id)
    )
    return result.scalar_one_or_none()


async def create_media_item(db: AsyncSession, media_data: dict) -> MediaItem:
    db_media = MediaItem(**media_data)
    db.add(db_media)
    await db.commit()
    await db.refresh(db_media)
    return db_media


async def update_media_item(db: AsyncSession, media_id: int, media_update: MediaItemUpdate) -> Optional[MediaItem]:
    db_media = await get_media_item_by_id(db, media_id)
    if not db_media:
        return None
    
    update_data = media_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_media, field, value)
    
    await db.commit()
    await db.refresh(db_media)
    return db_media


async def delete_media_item(db: AsyncSession, media_id: int) -> bool:
    db_media = await get_media_item_by_id(db, media_id)
    if not db_media:
        return False
    
    # Delete associated files
    if db_media.file_path and os.path.exists(db_media.file_path):
        os.remove(db_media.file_path)
    
    if db_media.thumbnail_path and os.path.exists(db_media.thumbnail_path):
        os.remove(db_media.thumbnail_path)
    
    await db.delete(db_media)
    await db.commit()
    return True


async def get_all_model_names(db: AsyncSession) -> List[str]:
    """Get all unique model names for search suggestions"""
    result = await db.execute(
        select(MediaItem.model_name).distinct()
    )
    return list(result.scalars().all())
