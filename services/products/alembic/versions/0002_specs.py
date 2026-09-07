"""Характеристики ламп для фильтров витрины."""

import sqlalchemy as sa
from alembic import op

revision = "0002_specs"
down_revision = "0001_create_products"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("products", sa.Column("socket", sa.String(16)))
    op.add_column("products", sa.Column("watts", sa.Numeric(6, 2)))
    op.add_column("products", sa.Column("kelvin", sa.Integer()))


def downgrade():
    for field in ("kelvin", "watts", "socket"):
        op.drop_column("products", field)
