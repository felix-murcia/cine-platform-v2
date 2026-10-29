"""initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-10-27 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "movies",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False, index=True),
        sa.Column("year", sa.Integer(), nullable=True, index=True),
        sa.Column("path", sa.Text(), nullable=False, server_default=""),
        sa.Column("filename", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("thumbnail", sa.Text(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=True),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("imdb_id", sa.String(length=50), nullable=True, index=True),
        sa.Column("plot", sa.Text(), nullable=True),
        sa.Column("genre", sa.String(length=100), nullable=True, index=True),
        sa.Column("director", sa.String(length=255), nullable=True),
        sa.Column("actors", sa.Text(), nullable=True),
        sa.Column("poster", sa.Text(), nullable=True),
        sa.Column("imdb_rating", sa.Float(), nullable=True),
        sa.Column("runtime", sa.Integer(), nullable=True),
        sa.Column("language", sa.String(length=50), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("awards", sa.Text(), nullable=True),
        sa.Column("box_office", sa.String(length=100), nullable=True),
        sa.Column("production", sa.String(length=255), nullable=True),
        sa.Column("codec", sa.String(length=50), nullable=True),
        sa.Column("resolution", sa.String(length=50), nullable=True),
        sa.Column("is_optimized", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("optimized_profile", sa.String(length=100), nullable=True),
        sa.Column("metadata_source", sa.String(length=50), nullable=False, server_default="local"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "series",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False, index=True),
        sa.Column("year_start", sa.Integer(), nullable=True, index=True),
        sa.Column("year_end", sa.Integer(), nullable=True),
        sa.Column("path", sa.Text(), nullable=False, server_default=""),
        sa.Column("thumbnail", sa.Text(), nullable=True),
        sa.Column("imdb_id", sa.String(length=50), nullable=True, index=True),
        sa.Column("plot", sa.Text(), nullable=True),
        sa.Column("genre", sa.String(length=100), nullable=True, index=True),
        sa.Column("creator", sa.String(length=255), nullable=True),
        sa.Column("actors", sa.Text(), nullable=True),
        sa.Column("poster", sa.Text(), nullable=True),
        sa.Column("imdb_rating", sa.Float(), nullable=True),
        sa.Column("total_seasons", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "episodes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("serie_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("season", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("episode_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("title", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("path", sa.Text(), nullable=False, server_default=""),
        sa.Column("filename", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("thumbnail", sa.Text(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=True),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("imdb_id", sa.String(length=50), nullable=True),
        sa.Column("plot", sa.Text(), nullable=True),
        sa.Column("aired_date", sa.String(length=50), nullable=True),
        sa.Column("codec", sa.String(length=50), nullable=True),
        sa.Column("resolution", sa.String(length=50), nullable=True),
        sa.Column("is_optimized", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["serie_id"], ["series.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True, index=True),
        sa.Column("username", sa.String(length=100), nullable=False, index=True),
        sa.Column("role", sa.String(length=50), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("oauth_provider", sa.String(length=100), nullable=True),
        sa.Column("oauth_id", sa.String(length=255), nullable=True),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("last_login", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "progress",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("media_type", sa.String(length=50), nullable=False, server_default="movie"),
        sa.Column("media_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("watch_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_watched", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "watch_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("media_type", sa.String(length=50), nullable=False, server_default="movie"),
        sa.Column("media_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("watch_date", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("duration_watched", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "favorites",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("media_type", sa.String(length=50), nullable=False, server_default="movie"),
        sa.Column("media_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "comments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("username", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column("movie_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("movie_title", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("tmdb_id", sa.Integer(), nullable=True),
        sa.Column("comment_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("parent_comment_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("is_spoiler", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_edited", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("likes_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("replies_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_reported", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("hidden_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "optimization_jobs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("movie_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="queued"),
        sa.Column("profile", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("result_file_path", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("optimization_jobs")
    op.drop_table("comments")
    op.drop_table("favorites")
    op.drop_table("watch_history")
    op.drop_table("progress")
    op.drop_table("users")
    op.drop_table("episodes")
    op.drop_table("series")
    op.drop_table("movies")
