"""Add project association to existing retrosynthesis jobs."""

from alembic import op
import sqlalchemy as sa

revision = "0002_project_link"
down_revision = "0001_legacy_v1"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "jobs" not in tables:
        raise RuntimeError("Cannot upgrade the v1 schema: jobs table is missing.")
    columns = {column["name"] for column in sa.inspect(bind).get_columns("jobs")}
    if "project_id" not in columns:
        with op.batch_alter_table("jobs", recreate="always") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "project_id", sa.Integer(),
                    sa.ForeignKey("projects.id", name="fk_jobs_project_id_projects"),
                    nullable=True,
                )
            )
    if "schema_meta" in tables:
        updated = bind.exec_driver_sql("UPDATE schema_meta SET version = 2")
        if updated.rowcount == 0:
            bind.exec_driver_sql("INSERT INTO schema_meta (version) VALUES (2)")


def downgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("jobs")}
    if "project_id" in columns:
        with op.batch_alter_table("jobs") as batch_op:
            batch_op.drop_column("project_id")
    if "schema_meta" in sa.inspect(bind).get_table_names():
        bind.exec_driver_sql("UPDATE schema_meta SET version = 1")
