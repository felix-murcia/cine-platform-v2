"""Seed reproducible de la base de datos E2E para el test de streaming (B1 paso 5).

Inserta una pelicula y un usuario de prueba cuyo `media_id` coincide con el UUID
del fixture de video en `tests/fixtures/movie/11111111-1111-1111-1111-111111111111.mp4`,
de modo que el endpoint de emision `/player/stream/movie/{id}` encuentre el fichero
y firme un token de stream para consumirlo.

Idempotente: si los registros ya existen, no los duplica.
"""

import os

import psycopg2  # type: ignore[import-untyped]

MOVIE_ID = "11111111-1111-1111-1111-111111111111"
MOVIE_TITLE = "E2E Stream Test"
# Ruta relativa a MOVIES_FOLDER (el adaptador espera "movies/..." o "series/...")
MOVIE_PATH = os.path.join("movies", "movie", f"{MOVIE_ID}.mp4")

USER_ID = "00000000-0000-4000-8000-000000000001"
USER_EMAIL = "ana@example.com"
USER_USERNAME = "e2euser"
USER_OAUTH_ID = "oauth-user-1"  # coincide con el sub del OAuth2 mock de Fase 9

OTHER_USER_ID = "00000000-0000-4000-8000-000000000002"
OTHER_USER_EMAIL = "otro@example.com"
OTHER_USER_USERNAME = "e2eother"
OTHER_USER_OAUTH_ID = "oauth-user-2"

ADMIN_USER_ID = "00000000-0000-4000-8000-000000000003"
ADMIN_USER_EMAIL = "admin@example.com"
ADMIN_USER_USERNAME = "admin"
ADMIN_USER_OAUTH_ID = "oauth-admin"

USERS = (
    (USER_ID, USER_EMAIL, USER_USERNAME, "user", USER_OAUTH_ID),
    (OTHER_USER_ID, OTHER_USER_EMAIL, OTHER_USER_USERNAME, "user", OTHER_USER_OAUTH_ID),
    (
        ADMIN_USER_ID,
        ADMIN_USER_EMAIL,
        ADMIN_USER_USERNAME,
        "admin",
        ADMIN_USER_OAUTH_ID,
    ),
)

COMMENT_ANA_ID = "aaaaaaaa-0000-4000-8000-000000000001"
COMMENT_OTRO_ID = "bbbbbbbb-0000-4000-8000-000000000002"


def main() -> None:
    database_url = os.environ.get(
        "DATABASE_URL",
        "postgresql://cine_user:cine_pass@localhost:5436/cine_platform",
    )
    conn = psycopg2.connect(database_url)
    try:
        with conn.cursor() as cur:
            # Tabla de usuarios (src.user.adapters.persistence.user_model.UserModel).
            # El administrador permite el E2E de B6 (editar y borrar comentarios
            # ajenos); "otro" es el autor del comentario ajeno.
            for user_id, email, username, role, oauth_id in USERS:
                cur.execute(
                    """
                    INSERT INTO users (id, email, username, role, oauth_provider, oauth_id, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        email = EXCLUDED.email,
                        username = EXCLUDED.username,
                        oauth_id = EXCLUDED.oauth_id,
                        is_active = EXCLUDED.is_active
                    """,
                    (user_id, email, username, role, "oauth2", oauth_id, True),
                )
            # Tabla de peliculas (src.catalog.adapters.persistence.movie_model.MovieModel)
            cur.execute(
                """
                INSERT INTO movies (id, title, path, filename, genre, year, poster)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    title = EXCLUDED.title,
                    path = EXCLUDED.path,
                    filename = EXCLUDED.filename
                """,
                (
                    MOVIE_ID,
                    MOVIE_TITLE,
                    MOVIE_PATH,
                    f"{MOVIE_ID}.mp4",
                    "E2E",
                    2024,
                    None,
                ),
            )
        conn.commit()
        print(
            f"Seed E2E OK: usuario {USER_ID}, pelicula {MOVIE_ID} ({MOVIE_TITLE}) en {MOVIE_PATH}"
        )

        # Insertar 2 comentarios para el test de la UI de comentarios (B6):
        # uno del usuario E2E (ana, autor) y otro de un usuario ajeno (otro).
        from datetime import UTC, datetime

        now = datetime.now(UTC)
        with conn.cursor() as cur2:
            cur2.execute(
                """
                INSERT INTO comments (id, user_id, username, avatar_url, movie_id, movie_title, tmdb_id,
                    comment_text, parent_comment_id, is_spoiler, is_edited, likes_count, replies_count,
                    is_reported, is_hidden, hidden_reason, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET comment_text = EXCLUDED.comment_text, is_edited = EXCLUDED.is_edited
                """,
                (
                    COMMENT_ANA_ID,
                    USER_ID,
                    USER_USERNAME,
                    None,
                    MOVIE_ID,
                    MOVIE_TITLE,
                    None,
                    "Gran película",
                    None,
                    False,
                    False,
                    0,
                    0,
                    False,
                    False,
                    None,
                    now,
                    now,
                ),
            )
            cur2.execute(
                """
                INSERT INTO comments (id, user_id, username, avatar_url, movie_id, movie_title, tmdb_id,
                    comment_text, parent_comment_id, is_spoiler, is_edited, likes_count, replies_count,
                    is_reported, is_hidden, hidden_reason, created_at, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET comment_text = EXCLUDED.comment_text, is_edited = EXCLUDED.is_edited
                """,
                (
                    COMMENT_OTRO_ID,
                    OTHER_USER_ID,
                    OTHER_USER_USERNAME,
                    None,
                    MOVIE_ID,
                    MOVIE_TITLE,
                    None,
                    "El creador merece crédito",
                    None,
                    False,
                    False,
                    0,
                    0,
                    False,
                    False,
                    None,
                    now,
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
