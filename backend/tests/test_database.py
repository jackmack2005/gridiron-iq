
import os

import pytest

from app.core.config import (
    DatabaseSettings,
    load_database_settings
)

from app.db.session import (
    get_engine,
    get_session_factory
)


TEST_ENV = {
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
    "DB_NAME": "gridiron_iq_test",
    "DB_USER": "test_user",
    "DB_PASSWORD": "test_password"
}


@pytest.fixture
def database_environment(monkeypatch):

    # Prevent tests from reading real credentials.
    monkeypatch.setattr(
        "app.core.config.load_dotenv",
        lambda **kwargs: False
    )

    for key, value in TEST_ENV.items():

        monkeypatch.setenv(key, value)

    get_session_factory.cache_clear()
    get_engine.cache_clear()

    yield

    get_session_factory.cache_clear()

    # Dispose of the test engine if one was created.
    if get_engine.cache_info().currsize:

        get_engine().dispose()

    get_engine.cache_clear()


def test_load_database_settings(
    database_environment
):

    settings = load_database_settings()

    assert settings.host == "localhost"
    assert settings.port == 5432

    assert settings.name == "gridiron_iq_test"
    assert settings.user == "test_user"

    assert settings.password == "test_password"


def test_database_url(
    database_environment
):

    settings = load_database_settings()

    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "localhost"
    assert url.port == 5432

    assert url.database == "gridiron_iq_test"
    assert url.username == "test_user"


def test_password_hidden(
    database_environment
):

    settings = load_database_settings()

    assert settings.password not in repr(
        settings
    )

    assert settings.password not in str(
        settings.database_url
    )


def test_special_character_password():

    password = "example@password:/123"

    settings = DatabaseSettings(
        host="localhost",
        port=5432,
        name="gridiron_iq_test",
        user="test_user",
        password=password
    )

    assert settings.database_url.password == password


@pytest.mark.parametrize(
    "variable",
    [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]
)
def test_missing_configuration(
    database_environment,
    monkeypatch,
    variable
):

    monkeypatch.delenv(
        variable,
        raising=False
    )

    with pytest.raises(
        ValueError,
        match=variable
    ):

        load_database_settings()


@pytest.mark.parametrize(
    "port",
    ["invalid", "0", "65536", "-1"]
)
def test_invalid_database_port(
    database_environment,
    monkeypatch,
    port
):

    monkeypatch.setenv(
        "DB_PORT",
        port
    )

    with pytest.raises(ValueError):

        load_database_settings()


def test_shared_database_engine(
    database_environment
):

    first = get_engine()
    second = get_engine()

    assert first is second


def test_shared_session_factory(
    database_environment
):

    first = get_session_factory()
    second = get_session_factory()

    assert first is second


def test_independent_sessions(
    database_environment
):

    factory = get_session_factory()

    with factory() as first, factory() as second:

        assert first is not second


def test_database_engine_configuration(
    database_environment
):

    engine = get_engine()

    assert engine.url.database == "gridiron_iq_test"
    assert engine.url.drivername == "postgresql+psycopg"

    assert engine.pool.size() == 5
