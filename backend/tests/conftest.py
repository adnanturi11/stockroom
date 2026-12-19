import pytest
from app import create_app, db


@pytest.fixture(scope="session")
def flask_app():
    app = create_app("sqlite://")           # in-memory database: no PostgreSQL needed for unit tests
    app.config["TESTING"] = True
    return app


@pytest.fixture()
def client(flask_app):
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    return flask_app.test_client()
