
"""Add health report resolution tracking

Revision ID: 865ea771bc9b
Revises: 9b1f024d6b8b
Create Date: 2026-11-25 12:58:10.108931

"""

from alembic import op
import sqlalchemy as sa


revision = '865ea771bc9b'
down_revision = '9b1f024d6b8b'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('health_reports', schema=None) as batch_op:

        batch_op.add_column(
            sa.Column(
                'resolution_status',
                sa.String(length=20),
                nullable=False,
                server_default='active'
            )
        )

        batch_op.add_column(
            sa.Column('resolved_at', sa.DateTime(), nullable=True)
        )

        batch_op.add_column(
            sa.Column('resolution_notes', sa.Text(), nullable=True)
        )

    # Remove the temporary database default.
    with op.batch_alter_table('health_reports', schema=None) as batch_op:
        batch_op.alter_column(
            'resolution_status',
            existing_type=sa.String(length=20),
            server_default=None,
            existing_nullable=False
        )


def downgrade():
    with op.batch_alter_table('health_reports', schema=None) as batch_op:
        batch_op.drop_column('resolution_notes')
        batch_op.drop_column('resolved_at')
        batch_op.drop_column('resolution_status')
