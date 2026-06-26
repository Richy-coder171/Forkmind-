import os
from pathlib import Path

import pytest

from app.core.config import Settings, apply_cognee_environment
from app.schemas.api import MemoryCreate
from app.services.cognee_memory import CogneeAdapterError, CogneeMemoryAdapter
from app.services.memory_service import MemoryService


class FailingAdapter(CogneeMemoryAdapter):
    def __init__(self):
        pass

    async def remember(self, **kwargs):
        raise CogneeAdapterError("boom")


@pytest.mark.asyncio
async def test_memory_service_marks_failed_when_cognee_remember_fails(reset_state):
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        service = MemoryService(adapter=FailingAdapter())
        memory, conflicts = await service.create_memory(
            db,
            MemoryCreate(
                project_name="VegasPay",
                agent_name="Product Agent",
                content="The VegasPay product launch is scheduled for June 30, 2026.",
                source="Product planning meeting",
            ),
        )
        assert memory.status == "failed"
        assert conflicts == []
        assert "remember_failed" in memory.cognee_operation_status
    finally:
        db.close()


def test_real_cognee_mode_reports_missing_configuration():
    settings = Settings(cognee_mode="real", llm_api_key=None)
    with pytest.raises(CogneeAdapterError, match="missing LLM_API_KEY"):
        CogneeMemoryAdapter(settings)


def test_blank_embedding_dimensions_is_allowed():
    settings = Settings(embedding_dimensions="")
    assert settings.embedding_dimensions is None


def test_apply_cognee_environment_uses_absolute_workspace_paths(monkeypatch, tmp_path):
    for key in (
        "DATA_ROOT_DIRECTORY",
        "SYSTEM_ROOT_DIRECTORY",
        "CACHE_ROOT_DIRECTORY",
        "COGNEE_LOGS_DIR",
        "ENABLE_BACKEND_ACCESS_CONTROL",
    ):
        monkeypatch.delenv(key, raising=False)
    settings = Settings(
        cognee_data_root_directory=str(tmp_path / "data"),
        cognee_system_root_directory=str(tmp_path / "system"),
        cognee_cache_root_directory=str(tmp_path / "cache"),
        cognee_logs_dir=str(tmp_path / "logs"),
        enable_backend_access_control="false",
    )
    apply_cognee_environment(settings)
    expected = {
        "DATA_ROOT_DIRECTORY": tmp_path / "data",
        "SYSTEM_ROOT_DIRECTORY": tmp_path / "system",
        "CACHE_ROOT_DIRECTORY": tmp_path / "cache",
        "COGNEE_LOGS_DIR": tmp_path / "logs",
    }
    for key, path in expected.items():
        assert Path(os.environ[key]) == path
        assert path.exists()
    assert os.environ["ENABLE_BACKEND_ACCESS_CONTROL"] == "false"


def test_adapter_extracts_data_id_from_cognee_remember_result_shape():
    class RememberLike:
        items = [{"id": "cognee-data-id-1"}]

        def to_dict(self):
            return {"status": "completed", "items": self.items}

    adapter = CogneeMemoryAdapter(Settings(cognee_mode="fallback"))
    assert adapter._extract_data_id(RememberLike()) == "cognee-data-id-1"
    assert adapter._jsonable(RememberLike())["items"][0]["id"] == "cognee-data-id-1"


@pytest.mark.skipif(
    not pytest.importorskip("os").environ.get("RUN_REAL_COGNEE_TESTS")
    or not pytest.importorskip("os").environ.get("LLM_API_KEY"),
    reason="Set RUN_REAL_COGNEE_TESTS=1 and LLM_API_KEY to run the optional real Cognee integration test.",
)
@pytest.mark.asyncio
async def test_optional_real_cognee_lifecycle():
    adapter = CogneeMemoryAdapter()
    assert adapter.health()["mode"] == "real"
    remembered = await adapter.remember(
        content="Real Cognee integration test memory.",
        dataset_name="forkmind_real_integration_test",
        session_id="session_real_test",
        metadata={"memory_id": "real-test"},
        self_improvement=False,
    )
    assert remembered.status
    recalled = await adapter.recall(query="Real Cognee integration test memory", dataset_name="forkmind_real_integration_test")
    assert recalled.status
