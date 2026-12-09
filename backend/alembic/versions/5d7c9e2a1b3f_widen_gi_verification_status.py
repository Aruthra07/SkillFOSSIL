"""widen_gi_verification_status

Revision ID: 5d7c9e2a1b3f
Revises: 403441fdf9cf
Create Date: 2026-12-09 16:15:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "5d7c9e2a1b3f"
down_revision: Union[str, None] = "403441fdf9cf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _dialect_name() -> str:
    ctx = op.get_context()
    return getattr(getattr(ctx, "dialect", None), "name", "")


def upgrade() -> None:
    if _dialect_name() == "sqlite":
        with op.batch_alter_table("gi_products", schema=None) as batch_op:
            batch_op.alter_column(
                "verification_status",
                existing_type=sa.String(length=48),
                type_=sa.String(length=120),
                existing_nullable=False,
            )
    else:
        op.alter_column(
            "gi_products",
            "verification_status",
            existing_type=sa.String(length=48),
            type_=sa.String(length=120),
            existing_nullable=False,
        )


def downgrade() -> None:
    if _dialect_name() == "sqlite":
        with op.batch_alter_table("gi_products", schema=None) as batch_op:
            batch_op.alter_column(
                "verification_status",
                existing_type=sa.String(length=120),
                type_=sa.String(length=48),
                existing_nullable=False,
            )
    else:
        op.alter_column(
            "gi_products",
            "verification_status",
            existing_type=sa.String(length=120),
            type_=sa.String(length=48),
            existing_nullable=False,
        )
