import pytest

from app import create_app


@pytest.fixture()
def app():
    return create_app(
        {
            "TESTING": True,
            "MAX_CONTENT_LENGTH": 2 * 1024 * 1024,
            "MAX_FILES": 20,
            "MAX_FILE_BYTES": 128 * 1024,
            "OLLAMA_TIMEOUT": 1,
        }
    )


@pytest.fixture()
def client(app):
    return app.test_client()
