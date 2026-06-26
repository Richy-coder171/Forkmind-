import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["DATABASE_URL"] = f"sqlite:///{ROOT / 'test_forkmind.db'}"
os.environ["COGNEE_MODE"] = "fallback"
os.environ["FALLBACK_STORE_PATH"] = str(ROOT / "data" / "test_fallback_memory.json")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    store = Path(os.environ["FALLBACK_STORE_PATH"])
    if store.exists():
        store.unlink()
    yield
    Base.metadata.drop_all(bind=engine)
    if store.exists():
        store.unlink()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)

