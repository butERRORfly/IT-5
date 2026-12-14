"""seed base roles

Revision ID: 7a3344c5a66c
Revises: 58714f429c0a
Create Date: 2026-12-11 07:03:21.376002

"""
from typing import Sequence, Union
from uuid import NAMESPACE_URL, uuid5

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7a3344c5a66c'
down_revision: Union[str, Sequence[str], None] = '58714f429c0a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    roles = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
    )

    op.bulk_insert(
        roles,
        [
            {"id": uuid5(NAMESPACE_URL, "rental_cars:role:client"), "code": "client", "name": "Клиент"},
            {"id": uuid5(NAMESPACE_URL, "rental_cars:role:admin"), "code": "admin", "name": "Администратор"},
        ],
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
