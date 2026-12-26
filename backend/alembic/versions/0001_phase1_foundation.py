"""Phase 1 foundation: users, scans, targets, target_scopes, audit_logs, revoked_tokens.

Revision ID: 0001_phase1_foundation
Revises:
Create Date: 2026-12-26

The migration guards every create with an existence check. This makes it safe
for both fresh databases and existing SecureScan 1.x databases that were
created with SQLAlchemy `create_all` (no Alembic version table yet), so no
existing data is lost or overwritten.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0001_phase1_foundation"
down_revision = None
branch_labels = None
depends_on = None


def _existing_tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def _existing_indexes(table: str) -> set[str]:
    inspector = inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {index["name"] for index in inspector.get_indexes(table)}


def _create_index(name: str, table: str, columns: list[str], *, unique: bool = False) -> None:
    if name not in _existing_indexes(table):
        op.create_index(name, table, columns, unique=unique)


def upgrade() -> None:
    tables = _existing_tables()

    # --- users (existing model, compatible columns) ---
    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("hashed_password", sa.String(length=255), nullable=False),
            sa.Column("full_name", sa.String(length=120), nullable=True),
            sa.Column("disabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
    _create_index("ix_users_email", "users", ["email"], unique=True)

    # --- scans (existing scan history) ---
    if "scans" not in tables:
        op.create_table(
            "scans",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("normalized_url", sa.String(length=2048), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("security_score", sa.Integer(), nullable=False),
            sa.Column("rating", sa.String(length=24), nullable=False),
            sa.Column("https_status", sa.String(length=16), nullable=True),
            sa.Column("headers_status", sa.String(length=16), nullable=True),
            sa.Column("cookies_status", sa.String(length=16), nullable=True),
            sa.Column("tls_status", sa.String(length=16), nullable=True),
            sa.Column("response_time_ms", sa.Integer(), nullable=True),
            sa.Column("scan_duration_ms", sa.Integer(), nullable=True),
            sa.Column("report", sa.JSON(), nullable=False),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
    _create_index("ix_scans_user_id", "scans", ["user_id"])
    _create_index("ix_scans_hostname", "scans", ["hostname"])
    _create_index("ix_scans_created_at", "scans", ["created_at"])

    # --- targets ---
    if "targets" not in tables:
        op.create_table(
            "targets",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("normalized_url", sa.String(length=2048), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("scheme", sa.String(length=8), nullable=False),
            sa.Column("port", sa.Integer(), nullable=True),
            sa.Column("path", sa.String(length=2048), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("user_id", "normalized_url", name="uq_targets_user_normalized_url"),
        )
    _create_index("ix_targets_user_id", "targets", ["user_id"])
    _create_index("ix_targets_hostname", "targets", ["hostname"])
    _create_index("ix_targets_created_at", "targets", ["created_at"])
    _create_index("ix_targets_user_created_at", "targets", ["user_id", "created_at"])

    # --- target_scopes ---
    if "target_scopes" not in tables:
        op.create_table(
            "target_scopes",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "target_id",
                sa.Integer(),
                sa.ForeignKey("targets.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("scope_type", sa.String(length=16), nullable=False),
            sa.Column("value", sa.String(length=2048), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint(
                "target_id", "scope_type", "value", name="uq_target_scopes_target_type_value"
            ),
        )
    _create_index("ix_target_scopes_target_id", "target_scopes", ["target_id"])

    # --- audit_logs ---
    if "audit_logs" not in tables:
        op.create_table(
            "audit_logs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("action", sa.String(length=64), nullable=False),
            sa.Column("resource_type", sa.String(length=32), nullable=True),
            sa.Column("resource_id", sa.String(length=64), nullable=True),
            sa.Column("ip_address", sa.String(length=64), nullable=True),
            sa.Column("metadata", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
    _create_index("ix_audit_logs_user_created_at", "audit_logs", ["user_id", "created_at"])
    _create_index("ix_audit_logs_action", "audit_logs", ["action"])

    # --- revoked_tokens (server-side logout) ---
    if "revoked_tokens" not in tables:
        op.create_table(
            "revoked_tokens",
            sa.Column("jti", sa.String(length=64), primary_key=True),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("revoked_at", sa.DateTime(), nullable=False),
        )
    _create_index("ix_revoked_tokens_user_id", "revoked_tokens", ["user_id"])
    _create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"])


def downgrade() -> None:
    tables = _existing_tables()
    # Drop only the Phase 1 tables; existing users/scans tables are preserved
    # because they predate Phase 1 and may contain existing data.
    for table in ("revoked_tokens", "audit_logs", "target_scopes", "targets"):
        if table in tables:
            op.drop_table(table)
