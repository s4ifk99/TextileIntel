"""initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-04-01

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("crawler_config", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_table(
        "product_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("crawl_date", sa.Date(), nullable=False),
        sa.Column("identity_key", sa.String(length=256), nullable=False),
        sa.Column("product_url", sa.Text(), nullable=False),
        sa.Column("sku_key", sa.String(length=256), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=512), nullable=True),
        sa.Column("subcategory", sa.String(length=512), nullable=True),
        sa.Column("brand", sa.String(length=255), nullable=True),
        sa.Column("current_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("previous_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("promo_flag", sa.Boolean(), nullable=False),
        sa.Column("stock_status", sa.String(length=64), nullable=True),
        sa.Column("material_raw", sa.Text(), nullable=True),
        sa.Column("material_normalized", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("colour_raw", sa.String(length=512), nullable=True),
        sa.Column("colour_family", sa.String(length=128), nullable=True),
        sa.Column("size_variants", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("colour_variants", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("rating", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("review_count", sa.Integer(), nullable=True),
        sa.Column("badges", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("key_claims", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("raw_html_path", sa.String(length=1024), nullable=True),
        sa.Column("raw_payload_ref", sa.String(length=1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("company_id", "crawl_date", "identity_key", name="uq_snapshot_identity_day"),
    )
    op.create_index("ix_snapshots_company_date", "product_snapshots", ["company_id", "crawl_date"])
    op.create_table(
        "product_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("sku_key", sa.String(length=256), nullable=True),
        sa.Column("identity_key", sa.String(length=256), nullable=False),
        sa.Column("from_snapshot_id", sa.Integer(), nullable=True),
        sa.Column("to_snapshot_id", sa.Integer(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["from_snapshot_id"], ["product_snapshots.id"]),
        sa.ForeignKeyConstraint(["to_snapshot_id"], ["product_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_events_company_detected", "product_events", ["company_id", "detected_at"])
    op.create_table(
        "company_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("report_date", sa.Date(), nullable=False),
        sa.Column("format", sa.String(length=32), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("body_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("company_id", "report_date", "format", name="uq_report_company_day_format"),
    )


def downgrade() -> None:
    op.drop_table("company_reports")
    op.drop_index("ix_events_company_detected", table_name="product_events")
    op.drop_table("product_events")
    op.drop_index("ix_snapshots_company_date", table_name="product_snapshots")
    op.drop_table("product_snapshots")
    op.drop_table("companies")
