import asyncio
import json
from pathlib import Path

from app.core.config import get_settings
from app.services.cognee_memory import CogneeMemoryAdapter


def _clear_fallback_dataset(path: Path, dataset_name: str) -> None:
    if not path.exists():
        return
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["items"] = [item for item in payload.get("items", []) if item.get("dataset_name") != dataset_name]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


async def main() -> None:
    settings = get_settings()
    adapter = CogneeMemoryAdapter(settings)
    dataset = "forkmind_lifecycle_probe"
    session = "session_probe_product_agent"
    if adapter.health()["mode"] == "fallback":
        _clear_fallback_dataset(settings.fallback_store, dataset)
    results = {"health": adapter.health()}

    remember = await adapter.remember(
        content="Lifecycle probe memory: ForkMind remembers through Cognee.",
        dataset_name=dataset,
        session_id=session,
        metadata={"memory_id": "probe-memory", "source": "lifecycle probe"},
        self_improvement=False,
    )
    results["remember"] = {"status": remember.status, "data_id": remember.data_id}
    recall = await adapter.recall(query="What does ForkMind remember?", dataset_name=dataset, session_id=session)
    results["recall"] = {"status": recall.status, "items": len(recall.items), "answer": recall.answer}
    improve = await adapter.improve(dataset_name=dataset, session_ids=[session])
    results["improve"] = {"status": improve.status, "raw": improve.raw}

    restarted_adapter = CogneeMemoryAdapter(settings)
    fresh_recall = await restarted_adapter.recall(query="What does ForkMind remember?", dataset_name=dataset)
    results["fresh_recall_after_adapter_restart"] = {
        "status": fresh_recall.status,
        "items": len(fresh_recall.items),
        "answer": fresh_recall.answer,
    }

    secret = await restarted_adapter.remember(
        content="Temporary deployment API key: demo-secret-123",
        dataset_name=dataset,
        session_id="session_probe_secret",
        metadata={"memory_id": "probe-secret", "source": "lifecycle probe"},
        self_improvement=False,
    )
    before_forget = await restarted_adapter.recall(query="temporary deployment API key", dataset_name=dataset)
    forget = await restarted_adapter.forget(dataset_name=dataset, data_id=secret.data_id or "")
    after_forget = await restarted_adapter.recall(query="temporary deployment API key", dataset_name=dataset)
    results["forget"] = {
        "status": forget.status,
        "before_items": len(before_forget.items),
        "after_items": len(after_forget.items),
        "secret_absent": all("demo-secret-123" not in item.content for item in after_forget.items),
    }

    output = Path("backend/logs/cognee_lifecycle_probe.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())
