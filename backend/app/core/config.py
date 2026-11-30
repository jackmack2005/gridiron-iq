
import os

from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


# Locate the backend directory regardless of
# the current terminal working directory.
BACKEND_DIR = Path(__file__).resolve().parents[2]

ENV_FILE = BACKEND_DIR / ".env"


@dataclass(frozen=True)
class DatabaseSettings:

    host: str
    port: int
    name: str
    user: str

    # Prevent the password from appearing
    # in the dataclass's normal representation.
    password: str = field(repr=False)

    @property
    def database_url(self) -> URL:
        """Construct a SQLAlchemy database URL."""

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.name
        )


def load_database_settings() -> DatabaseSettings:
    """Load and validate database configuration."""

    load_dotenv(
        dotenv_path=ENV_FILE,
        override=False
    )

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise ValueError(
            f"Missing database configuration: "
            f"{missing_variables}"
        )

    try:
        port = int(os.environ["DB_PORT"])

    except ValueError as exc:
        raise ValueError(
            "DB_PORT must be a valid integer."
        ) from exc

    if not 1 <= port <= 65535:
        raise ValueError(
            "DB_PORT must be between 1 and 65535."
        )

    return DatabaseSettings(
        host=os.environ["DB_HOST"],
        port=port,
        name=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"]
    )
