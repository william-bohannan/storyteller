"""story seed tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("stories", sa.Column("synopsis", sa.Text(), nullable=True))
    op.add_column("stories", sa.Column("player_name", sa.String(length=80), nullable=True))
    op.add_column(
        "stories",
        sa.Column(
            "genres",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "stories",
        sa.Column(
            "tones",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column("stories", sa.Column("character_prompt", sa.Text(), nullable=True))
    op.add_column("stories", sa.Column("situation", sa.Text(), nullable=True))
    op.add_column("stories", sa.Column("provider", sa.String(length=32), nullable=True))
    op.add_column("stories", sa.Column("model", sa.String(length=128), nullable=True))
    op.add_column("stories", sa.Column("current_scene_id", sa.Uuid(as_uuid=True), nullable=True))

    op.create_table(
        "characters",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("story_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=64), nullable=False, server_default="supporting"),
        sa.Column("is_protagonist", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("profile", sa.Text(), nullable=True),
        sa.Column(
            "traits",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_characters_story_id", "characters", ["story_id"])

    op.create_table(
        "plots",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("story_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False, server_default="subplot"),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("current_stage", sa.Text(), nullable=True),
        sa.Column("stakes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_plots_story_id", "plots", ["story_id"])

    op.create_table(
        "world_states",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("story_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("time_label", sa.String(length=255), nullable=True),
        sa.Column("atmosphere", sa.Text(), nullable=True),
        sa.Column(
            "flags",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "extras",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("story_id", name="uq_world_states_story_id"),
    )

    op.create_table(
        "scenes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("story_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("is_opening", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("story_id", "sequence", name="uq_scenes_story_sequence"),
    )
    op.create_index("ix_scenes_story_id", "scenes", ["story_id"])

    op.create_table(
        "choices",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("scene_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("consequence", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("selected_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["scene_id"], ["scenes.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_choices_scene_id", "choices", ["scene_id"])


def downgrade() -> None:
    op.drop_index("ix_choices_scene_id", table_name="choices")
    op.drop_table("choices")
    op.drop_index("ix_scenes_story_id", table_name="scenes")
    op.drop_table("scenes")
    op.drop_table("world_states")
    op.drop_index("ix_plots_story_id", table_name="plots")
    op.drop_table("plots")
    op.drop_index("ix_characters_story_id", table_name="characters")
    op.drop_table("characters")
    op.drop_column("stories", "current_scene_id")
    op.drop_column("stories", "model")
    op.drop_column("stories", "provider")
    op.drop_column("stories", "situation")
    op.drop_column("stories", "character_prompt")
    op.drop_column("stories", "tones")
    op.drop_column("stories", "genres")
    op.drop_column("stories", "player_name")
    op.drop_column("stories", "synopsis")
