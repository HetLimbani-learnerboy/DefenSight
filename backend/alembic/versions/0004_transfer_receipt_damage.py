"""Record damaged quantities separately from usable receipts."""

from alembic import op
import sqlalchemy as sa


revision = "0004_transfer_receipt_damage"
down_revision = "0003_reviewer_role"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "transfer_receipts",
        sa.Column("damaged_quantity", sa.Numeric(14, 3), nullable=False, server_default="0"),
    )
    op.create_check_constraint(
        "ck_receipt_damaged_range",
        "transfer_receipts",
        "damaged_quantity >= 0 AND damaged_quantity <= received_quantity",
    )


def downgrade():
    damaged = op.get_bind().exec_driver_sql(
        "SELECT 1 FROM transfer_receipts WHERE damaged_quantity > 0 LIMIT 1"
    ).first()
    if damaged:
        raise RuntimeError("Cannot remove receipt damage history while damaged quantities are recorded.")
    op.drop_constraint("ck_receipt_damaged_range", "transfer_receipts", type_="check")
    op.drop_column("transfer_receipts", "damaged_quantity")
