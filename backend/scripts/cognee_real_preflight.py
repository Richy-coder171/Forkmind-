import inspect
import json
from importlib import metadata

from app.core.config import apply_cognee_environment, get_settings
from app.services.cognee_memory import CogneeAdapterError, CogneeMemoryAdapter


def main() -> None:
    settings = get_settings()
    apply_cognee_environment(settings)
    payload = {
        "requested_mode": settings.cognee_mode,
        "tested_version": settings.cognee_tested_version,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "llm_endpoint_set": bool(settings.llm_endpoint),
        "llm_api_key_set": bool(settings.llm_api_key),
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
        "embedding_dimensions": settings.embedding_dimensions,
        "missing_for_real_mode": settings.real_cognee_missing,
    }
    try:
        import cognee  # type: ignore

        payload["installed_version"] = metadata.version("cognee")
        payload["signatures"] = {
            name: str(inspect.signature(getattr(cognee, name)))
            for name in ("remember", "recall", "improve", "forget")
            if hasattr(cognee, name)
        }
    except Exception as exc:
        payload["installed_version"] = None
        payload["import_error"] = str(exc)

    try:
        payload["adapter_health"] = CogneeMemoryAdapter(settings).health()
    except CogneeAdapterError as exc:
        payload["adapter_health"] = {"available": False, "error": str(exc)}

    print(json.dumps(payload, indent=2, default=str))


if __name__ == "__main__":
    main()
