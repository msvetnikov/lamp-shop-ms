"""Сохраняем способ оплаты и приводим статусы старых заказов к API."""

import sqlalchemy as sa
from alembic import op

revision = "0002_payment"
down_revision = "0001_create_orders"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "orders", sa.Column("payment", sa.String(10), nullable=False, server_default="card")
    )
    op.execute("""
        UPDATE orders SET status = CASE upper(status)
            WHEN 'CONFIRMED' THEN 'processing'
            WHEN 'PAID' THEN 'completed'
            ELSE lower(status)
        END
    """)


def downgrade():
    op.drop_column("orders", "payment")
