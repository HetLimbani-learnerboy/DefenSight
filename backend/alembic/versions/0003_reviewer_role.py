"""Allow the read-only Reviewer development role."""

from alembic import op


revision = "0003_reviewer_role"
down_revision = "0002_transfer_dispatch_ledger"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_role_name", "roles", type_="check")
    op.create_check_constraint(
        "ck_role_name",
        "roles",
        "role_name IN ('ADMINISTRATOR','INCIDENT_OFFICER','LOGISTICS_OFFICER','MAINTENANCE_OFFICER','REVIEWER')",
    )


def downgrade():
    exists = op.get_bind().exec_driver_sql("SELECT 1 FROM roles WHERE role_name = 'REVIEWER' LIMIT 1").first()
    if exists:
        raise RuntimeError("Cannot remove the REVIEWER role while it is present; preserve existing role data.")
    op.drop_constraint("ck_role_name", "roles", type_="check")
    op.create_check_constraint(
        "ck_role_name",
        "roles",
        "role_name IN ('ADMINISTRATOR','INCIDENT_OFFICER','LOGISTICS_OFFICER','MAINTENANCE_OFFICER')",
    )
