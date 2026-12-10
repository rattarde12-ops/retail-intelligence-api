import os
from collections.abc import Generator

import pytest
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session, sessionmaker


test_db_password = os.getenv("TEST_DB_PASSWORD")
if not test_db_password or not test_db_password.strip():
    raise RuntimeError(
        "TEST_DB_PASSWORD is required to run tests. Set it in your environment "
        "to the password for the retail_intelligence_test PostgreSQL database."
    )

test_database_url = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=test_db_password,
    host="localhost",
    port=5432,
    database="retail_intelligence_test",
)
if test_database_url.database != "retail_intelligence_test":
    raise RuntimeError(
        "Tests must never run against the development database; "
        "the test database must be retail_intelligence_test."
    )

# Ensure app.database uses the isolated test database when the app is imported.
os.environ["DATABASE_URL"] = test_database_url.render_as_string(
    hide_password=False
)

test_engine = create_engine(test_database_url)
TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    from app.database import get_db
    from app.main import app

    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    previous_override = app.dependency_overrides.get(get_db)

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield session
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()
