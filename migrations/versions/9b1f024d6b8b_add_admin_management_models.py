
"""Add admin management models

Revision ID: 9b1f024d6b8b
Revises: d4ef2b8b34c8
Create Date: 2026-11-24 19:34:55.139822
"""

from alembic import op
import sqlalchemy as sa


revision = '9b1f024d6b8b'
down_revision = 'd4ef2b8b34c8'
branch_labels = None
depends_on = None


def table_exists(table_name):
    inspector = sa.inspect(op.get_bind())
    return table_name in inspector.get_table_names()


def column_exists(table_name, column_name):
    inspector = sa.inspect(op.get_bind())
    columns = inspector.get_columns(table_name)
    return any(column['name'] == column_name for column in columns)


def upgrade():

    # Create only if the table does not already exist.
    if not table_exists('admin_activities'):
        op.create_table(
            'admin_activities',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('actor_id', sa.Integer(), nullable=True),
            sa.Column('action', sa.String(100), nullable=False),
            sa.Column('target_type', sa.String(50), nullable=True),
            sa.Column('target_id', sa.Integer(), nullable=True),
            sa.Column('details', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(
                ['actor_id'],
                ['users.id'],
                name='fk_admin_activities_actor_id'
            ),
            sa.PrimaryKeyConstraint('id')
        )

    if not table_exists('notification_campaigns'):
        op.create_table(
            'notification_campaigns',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('created_by_id', sa.Integer(), nullable=False),
            sa.Column('title', sa.String(150), nullable=False),
            sa.Column('message', sa.Text(), nullable=False),
            sa.Column('target_type', sa.String(30), nullable=False),
            sa.Column('village_id', sa.Integer(), nullable=True),
            sa.Column('severity', sa.String(30), nullable=False),
            sa.Column('recipient_count', sa.Integer(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(
                ['created_by_id'],
                ['users.id'],
                name='fk_notification_campaigns_created_by_id'
            ),
            sa.ForeignKeyConstraint(
                ['village_id'],
                ['villages.id'],
                name='fk_notification_campaigns_village_id'
            ),
            sa.PrimaryKeyConstraint('id')
        )

    # Add campaign_id to alerts if it is missing.
    if not column_exists('alerts', 'campaign_id'):
        with op.batch_alter_table('alerts') as batch_op:
            batch_op.add_column(
                sa.Column('campaign_id', sa.Integer(), nullable=True)
            )
            batch_op.alter_column(
                'is_read',
                existing_type=sa.BOOLEAN(),
                nullable=False
            )
            batch_op.create_foreign_key(
                'fk_alerts_campaign_id',
                'notification_campaigns',
                ['campaign_id'],
                ['id']
            )

    # Add created_by_id to reminders if it is missing.
    if not column_exists('reminders', 'created_by_id'):
        with op.batch_alter_table('reminders') as batch_op:
            batch_op.add_column(
                sa.Column('created_by_id', sa.Integer(), nullable=True)
            )
            batch_op.alter_column(
                'is_completed',
                existing_type=sa.BOOLEAN(),
                nullable=False
            )
            batch_op.create_foreign_key(
                'fk_reminders_created_by_id',
                'users',
                ['created_by_id'],
                ['id']
            )


def downgrade():

    if column_exists('reminders', 'created_by_id'):
        with op.batch_alter_table('reminders') as batch_op:
            batch_op.drop_constraint(
                'fk_reminders_created_by_id',
                type_='foreignkey'
            )
            batch_op.alter_column(
                'is_completed',
                existing_type=sa.BOOLEAN(),
                nullable=True
            )
            batch_op.drop_column('created_by_id')

    if column_exists('alerts', 'campaign_id'):
        with op.batch_alter_table('alerts') as batch_op:
            batch_op.drop_constraint(
                'fk_alerts_campaign_id',
                type_='foreignkey'
            )
            batch_op.alter_column(
                'is_read',
                existing_type=sa.BOOLEAN(),
                nullable=True
            )
            batch_op.drop_column('campaign_id')

    if table_exists('notification_campaigns'):
        op.drop_table('notification_campaigns')

    if table_exists('admin_activities'):
        op.drop_table('admin_activities')
