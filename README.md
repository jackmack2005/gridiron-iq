# gridiron-iq
A full-stack fantasy football analytics platform featuring player statistics, trade evaluation, matchup analysis and intelligent roster optimization.

## Database Setup

GridironIQ uses PostgreSQL for persistent NFL player statistics storage, SQLAlchemy for database operations, and Alembic for schema migrations.

### Prerequisites

- Python 3.12
- PostgreSQL
- A configured PostgreSQL database and application user

### Configuration

Create a PostgreSQL database named `gridiron_iq` and an application user named `gridiron_app`, with appropriate permissions to manage the development database.

Navigate to the backend directory and install the required dependencies:

```bash
cd backend
python -m pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and configure your local database credentials.

Never commit the `.env` file or real database passwords.

### Verify Database Connectivity

```bash
python -m scripts.check_database
```

### Apply Database Migrations

```bash
python -m alembic upgrade head
```

### Import NFL Statistics

```bash
python -m scripts.import_nfl_data --season 2025
```

The ingestion pipeline validates and imports supported regular-season NFL player statistics for quarterbacks, running backs, wide receivers and tight ends.

Reimporting a season replaces its stored weekly statistics within a single transaction.

### Verify Imported Data

```bash
python -m scripts.verify_import --season 2025
```

### Start the API

```bash
python -m uvicorn app.main:app --reload
```

Interactive API documentation is available at:

http://127.0.0.1:8000/docs

### Run Automated Tests

```bash
python -m pytest -v
```

### Data Refresh

Additional NFL seasons can be imported by specifying the desired year with `--season`.

After importing or refreshing data, restart the API server to invalidate its process-local analytics caches.

API requests for seasons that have not been imported will return a service unavailable response.