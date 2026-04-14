from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, DateTime, ForeignKey, Enum as SQLEnum, Text
from sqlalchemy.sql import func
import enum
from datetime import datetime


class MediaType(enum.Enum):
    IMAGE = "image"
    VIDEO = "video"


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    subcategories: Mapped[list["Subcategory"]] = relationship("Subcategory", back_populates="category", cascade="all, delete-orphan")
    media_items: Mapped[list["MediaItem"]] = relationship("MediaItem", back_populates="category", cascade="all, delete-orphan")


class Subcategory(Base):
    __tablename__ = "subcategories"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    category: Mapped["Category"] = relationship("Category", back_populates="subcategories")
    media_items: Mapped[list["MediaItem"]] = relationship("MediaItem", back_populates="subcategory", cascade="all, delete-orphan")
    
    __table_args__ = (
        # Unique constraint for subcategory name within a category
        {'sqlite_autoincrement': True},
    )


class MediaItem(Base):
    __tablename__ = "media_items"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # File paths
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    
    # Media type
    media_type: Mapped[MediaType] = mapped_column(SQLEnum(MediaType), nullable=False)
    
    # File info
    file_size: Mapped[int | None] = mapped_column(nullable=True)
    duration: Mapped[float | None] = mapped_column(nullable=True)  # For videos (in seconds)
    
    # Categories
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    subcategory_id: Mapped[int | None] = mapped_column(ForeignKey("subcategories.id", ondelete="SET NULL"), nullable=True)
    
    # Timestamps
    upload_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    category: Mapped["Category | None"] = relationship("Category", back_populates="media_items")
    subcategory: Mapped["Subcategory | None"] = relationship("Subcategory", back_populates="media_items")
