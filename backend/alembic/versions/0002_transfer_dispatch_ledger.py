"""Track quantities dispatched and expiry lots held in transit."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0002_transfer_dispatch_ledger"
down_revision = "0001_initial_relational_schema"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "transfer_lines",
        sa.Column("dispatched_quantity", sa.Numeric(14, 3), nullable=False, server_default="0"),
    )
    op.add_column(
        "transfer_lines",
        sa.Column("dispatched_batches", postgresql.JSONB(astext_type=sa.Text()), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
    )
    op.create_check_constraint(
        "ck_transfer_line_dispatch_range",
        "transfer_lines",
        "dispatched_quantity >= 0 AND (approved_quantity IS NULL OR dispatched_quantity <= approved_quantity)",
    )


def downgrade():
    populated = op.get_bind().exec_driver_sql(
        "SELECT 1 FROM transfer_lines WHERE dispatched_quantity > 0 LIMIT 1"
    ).first()
    if populated:
        raise RuntimeError("Cannot remove dispatch ledger columns while dispatched transfer history exists.")
    op.drop_constraint("ck_transfer_line_dispatch_range", "transfer_lines", type_="check")
    op.drop_column("transfer_lines", "dispatched_batches")
    op.drop_column("transfer_lines", "dispatched_quantity")
