"""Create local-only settings for Docker Compose and Flask once per checkout."""

from pathlib import Path
from secrets import token_urlsafe

env_path = Path(__file__).resolve().parents[1] / ".env"
password = token_urlsafe(32)
try:
    with env_path.open("x", encoding="utf-8") as settings:
        settings.write(
            f"POSTGRES_PASSWORD={password}\n"
            f"DATABASE_URL=postgresql://tracker:{password}@127.0.0.1:55432/tracker\n"
            f"SECRET_KEY={token_urlsafe(48)}\n"
        )
except FileExistsError:
    print("Existing .env kept.")
else:
    print("Created .env for the local PostgreSQL database.")
