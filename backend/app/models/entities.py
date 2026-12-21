"""SQLAlchemy ORM models matching Lost & Found Smart System v2 schema."""

from __future__ import annotations

from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    family: Mapped[str] = mapped_column(String(64), index=True)


class Zone(Base):
    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))


class ObjectItem(Base):
    __tablename__ = "objects"
    __table_args__ = (Index("ix_objects_lookup", "type", "status", "category_id", "event_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[str] = mapped_column(String(16))  # "lost" or "found"
    status: Mapped[str] = mapped_column(String(24), default="open")  # "open", "resolved", "closed"
    title: Mapped[str] = mapped_column(String(140))
    description: Mapped[str] = mapped_column(Text, default="")
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    zone_id: Mapped[int | None] = mapped_column(ForeignKey("zones.id"), nullable=True)
    event_date: Mapped[date] = mapped_column(Date, default=date.today)
    verification_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    category: Mapped[Category] = relationship()
    zone: Mapped[Zone | None] = relationship()
    images: Mapped[list[ImageItem]] = relationship(back_populates="object_item", cascade="all, delete-orphan")


class ImageItem(Base):
    __tablename__ = "images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    object_id: Mapped[int] = mapped_column(ForeignKey("objects.id"), index=True)
    file_path: Mapped[str] = mapped_column(String(500))
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    laplacian_variance: Mapped[float] = mapped_column(Float, default=0.0)
    mean_brightness: Mapped[float] = mapped_column(Float, default=0.0)
    is_acceptable: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    object_item: Mapped[ObjectItem] = relationship(back_populates="images")
    detected: Mapped[DetectedObject | None] = relationship(back_populates="image", uselist=False, cascade="all, delete-orphan")
    features: Mapped[list[ObjectFeature]] = relationship(back_populates="image", cascade="all, delete-orphan")


class DetectedObject(Base):
    __tablename__ = "detected_objects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"), unique=True)
    method: Mapped[str] = mapped_column(String(24))  # OTSU, CANNY, GRABCUT, MANUAL, KMEANS, WATERSHED
    bbox_x: Mapped[int] = mapped_column(Integer)
    bbox_y: Mapped[int] = mapped_column(Integer)
    bbox_w: Mapped[int] = mapped_column(Integer)
    bbox_h: Mapped[int] = mapped_column(Integer)
    mask_path: Mapped[str] = mapped_column(String(500), default="")

    image: Mapped[ImageItem] = relationship(back_populates="detected")


class ObjectFeature(Base):
    __tablename__ = "object_features"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"), index=True)
    feature_type: Mapped[str] = mapped_column(String(32))  # HSV_HIST, LAB_MOMENTS, PALETTE, HU, SHAPE_STATS, ORB, PHASH
    extractor_version: Mapped[str] = mapped_column(String(40), default="v2.0-classical")
    payload_json: Mapped[str] = mapped_column(Text)

    image: Mapped[ImageItem] = relationship(back_populates="features")


class MatchRecord(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("lost_object_id", "found_object_id", name="uq_lost_found_pair"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lost_object_id: Mapped[int] = mapped_column(ForeignKey("objects.id"), index=True)
    found_object_id: Mapped[int] = mapped_column(ForeignKey("objects.id"), index=True)
    score_total: Mapped[float] = mapped_column(Float)
    score_color: Mapped[float] = mapped_column(Float)
    score_shape: Mapped[float] = mapped_column(Float)
    score_orb: Mapped[float] = mapped_column(Float)
    score_location: Mapped[float] = mapped_column(Float)
    score_date: Mapped[float] = mapped_column(Float)
    score_inliers: Mapped[int] = mapped_column(Integer, default=0)
    label: Mapped[str] = mapped_column(String(24), default="weak")
    debug_image_path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), index=True)
    claimant_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    answer_text: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="pending")  # pending, accepted, rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
