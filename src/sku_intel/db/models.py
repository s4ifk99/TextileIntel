from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    crawler_config: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    snapshots: Mapped[list[ProductSnapshot]] = relationship(back_populates="company")
    events: Mapped[list[ProductEvent]] = relationship(back_populates="company")
    reports: Mapped[list[CompanyReport]] = relationship(back_populates="company")


class ProductSnapshot(Base):
    __tablename__ = "product_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    crawl_date: Mapped[date] = mapped_column(Date, nullable=False)
    identity_key: Mapped[str] = mapped_column(String(256), nullable=False)
    product_url: Mapped[str] = mapped_column(Text, nullable=False)
    sku_key: Mapped[str | None] = mapped_column(String(256), nullable=True)

    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(512), nullable=True)
    subcategory: Mapped[str | None] = mapped_column(String(512), nullable=True)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True)

    current_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    previous_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    promo_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    stock_status: Mapped[str | None] = mapped_column(String(64), nullable=True)

    material_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    material_normalized: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    colour_raw: Mapped[str | None] = mapped_column(String(512), nullable=True)
    colour_family: Mapped[str | None] = mapped_column(String(128), nullable=True)

    size_variants: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    colour_variants: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    rating: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    review_count: Mapped[int | None] = mapped_column(nullable=True)

    badges: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_claims: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)

    raw_html_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    raw_payload_ref: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    company: Mapped[Company] = relationship(back_populates="snapshots")

    __table_args__ = (
        UniqueConstraint("company_id", "crawl_date", "identity_key", name="uq_snapshot_identity_day"),
        Index("ix_snapshots_company_date", "company_id", "crawl_date"),
    )


class ProductEvent(Base):
    __tablename__ = "product_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    sku_key: Mapped[str | None] = mapped_column(String(256), nullable=True)
    identity_key: Mapped[str] = mapped_column(String(256), nullable=False)
    from_snapshot_id: Mapped[int | None] = mapped_column(
        ForeignKey("product_snapshots.id"), nullable=True
    )
    to_snapshot_id: Mapped[int | None] = mapped_column(
        ForeignKey("product_snapshots.id"), nullable=True
    )
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    company: Mapped[Company] = relationship(back_populates="events")

    __table_args__ = (Index("ix_events_company_detected", "company_id", "detected_at"),)


class CompanyReport(Base):
    __tablename__ = "company_reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    format: Mapped[str] = mapped_column(String(32), nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    company: Mapped[Company] = relationship(back_populates="reports")

    __table_args__ = (
        UniqueConstraint("company_id", "report_date", "format", name="uq_report_company_day_format"),
    )
