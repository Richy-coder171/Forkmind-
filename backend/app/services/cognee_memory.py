from __future__ import annotations

import asyncio
import inspect
import json
import logging
import re
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from app.core.config import Settings, apply_cognee_environment, get_settings

logger = logging.getLogger(__name__)


class CogneeAdapterError(RuntimeError):
    """Raised when a Cognee lifecycle operation fails."""


@dataclass
class CogneeRememberResult:
    data_id: str | None
    status: str
    raw: Any = None


@dataclass
class CogneeRecallItem:
    content: str
    score: float = 0.0
    data_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    source: str | None = None


@dataclass
class CogneeRecallResult:
    answer: str | None
    items: list[CogneeRecallItem]
    raw: Any = None
    status: str = "ok"


@dataclass
class CogneeImproveResult:
    status: str
    raw: Any = None


@dataclass
class CogneeForgetResult:
    status: str
    raw: Any = None


class CogneeMemoryAdapter:
    """Single integration point for Cognee remember, recall, improve, and forget."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        apply_cognee_environment(self.settings)
        self._cognee = None
        self._version: str | None = None
        self.mode = "fallback"
        try:
            self._version = metadata.version("cognee")
        except Exception:
            self._version = None
        if self.settings.cognee_mode == "auto" and not self.settings.has_real_cognee_config:
            self.mode = "fallback"
        elif self.settings.cognee_mode != "fallback":
            if self.settings.cognee_mode == "real" and not self.settings.has_real_cognee_config:
                missing = ", ".join(self.settings.real_cognee_missing)
                raise CogneeAdapterError(f"COGNEE_MODE=real requires real Cognee configuration: missing {missing}")
            try:
                import cognee  # type: ignore

                self._cognee = cognee
                self.mode = "real"
            except Exception as exc:
                if self.settings.cognee_mode == "real":
                    raise CogneeAdapterError(f"Cognee is required but unavailable: {exc}") from exc
                self.mode = "fallback"
        self.settings.fallback_store.parent.mkdir(parents=True, exist_ok=True)

    def health(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "installed_version": self._version,
            "tested_version": self.settings.cognee_tested_version,
            "available": self.mode == "real" or self.mode == "fallback",
            "real_ready": self.mode == "real",
            "fallback_reason": self._fallback_reason() if self.mode == "fallback" else None,
            "fallback_store": str(self.settings.fallback_store) if self.mode == "fallback" else None,
            "llm_provider": self.settings.llm_provider,
            "llm_model": self.settings.llm_model,
        }

    async def remember(
        self,
        *,
        content: str,
        dataset_name: str,
        session_id: str,
        metadata: dict[str, Any],
        self_improvement: bool = False,
    ) -> CogneeRememberResult:
        logger.info(
            "cognee remember start",
            extra={"extra": {"dataset": dataset_name, "session_id": session_id}},
        )
        try:
            if self.mode == "real":
                result = await self._real_remember(
                    content=content,
                    dataset_name=dataset_name,
                    session_id=session_id,
                    self_improvement=self_improvement,
                )
            else:
                result = self._fallback_remember(
                    content=content,
                    dataset_name=dataset_name,
                    session_id=session_id,
                    metadata=metadata,
                    self_improvement=self_improvement,
                )
            logger.info(
                "cognee remember completion",
                extra={"extra": {"dataset": dataset_name, "status": result.status, "data_id": result.data_id}},
            )
            return result
        except Exception as exc:
            logger.exception("cognee remember failed")
            raise CogneeAdapterError(str(exc)) from exc

    async def recall(
        self,
        *,
        query: str,
        dataset_name: str,
        session_id: str | None = None,
        top_k: int = 8,
    ) -> CogneeRecallResult:
        logger.info("cognee recall start", extra={"extra": {"dataset": dataset_name, "query": query}})
        try:
            if self.mode == "real":
                result = await self._real_recall(
                    query=query,
                    dataset_name=dataset_name,
                    session_id=session_id,
                    top_k=top_k,
                )
            else:
                result = self._fallback_recall(
                    query=query,
                    dataset_name=dataset_name,
                    session_id=session_id,
                    top_k=top_k,
                )
            logger.info(
                "cognee recall completion",
                extra={"extra": {"dataset": dataset_name, "status": result.status, "items": len(result.items)}},
            )
            return result
        except Exception as exc:
            logger.exception("cognee recall failed")
            raise CogneeAdapterError(str(exc)) from exc

    async def improve(self, *, dataset_name: str, session_ids: list[str]) -> CogneeImproveResult:
        logger.info("cognee improve start", extra={"extra": {"dataset": dataset_name, "sessions": session_ids}})
        try:
            if self.mode == "real":
                result = await self._real_improve(dataset_name=dataset_name, session_ids=session_ids)
            else:
                result = self._fallback_improve(dataset_name=dataset_name, session_ids=session_ids)
            logger.info(
                "cognee improve completion",
                extra={"extra": {"dataset": dataset_name, "status": result.status}},
            )
            return result
        except Exception as exc:
            logger.exception("cognee improve failed")
            raise CogneeAdapterError(str(exc)) from exc

    async def forget(self, *, dataset_name: str, data_id: str) -> CogneeForgetResult:
        logger.info("cognee forget start", extra={"extra": {"dataset": dataset_name, "data_id": data_id}})
        try:
            if self.mode == "real":
                result = await self._real_forget(dataset_name=dataset_name, data_id=data_id)
            else:
                result = self._fallback_forget(dataset_name=dataset_name, data_id=data_id)
            logger.info(
                "cognee forget completion",
                extra={"extra": {"dataset": dataset_name, "status": result.status}},
            )
            return result
        except Exception as exc:
            logger.exception("cognee forget failed")
            raise CogneeAdapterError(str(exc)) from exc

    async def _real_remember(
        self,
        *,
        content: str,
        dataset_name: str,
        session_id: str,
        self_improvement: bool,
    ) -> CogneeRememberResult:
        remember = getattr(self._cognee, "remember")
        kwargs = self._supported_kwargs(
            remember,
            {
                "dataset_name": dataset_name,
                "session_id": session_id,
                "self_improvement": self_improvement,
                "run_in_background": False,
                "llm_config": self._llm_config(),
                "embedding_config": self._embedding_config(),
            },
        )
        raw = await self._maybe_await(remember(content, **kwargs))
        data_id = self._extract_data_id(raw)
        return CogneeRememberResult(data_id=data_id, status="remembered", raw=self._jsonable(raw))

    async def _real_recall(
        self,
        *,
        query: str,
        dataset_name: str,
        session_id: str | None,
        top_k: int,
    ) -> CogneeRecallResult:
        recall = getattr(self._cognee, "recall")
        kwargs = self._supported_kwargs(
            recall,
            {
                "datasets": [dataset_name],
                "dataset_name": dataset_name,
                "session_id": session_id,
                "top_k": top_k,
                "include_references": True,
                "llm_config": self._llm_config(),
                "embedding_config": self._embedding_config(),
            },
        )
        raw = await self._maybe_await(recall(query, **kwargs))
        return CogneeRecallResult(answer=self._extract_answer(raw), items=self._normalize_recall(raw), raw=self._jsonable(raw))

    async def _real_improve(self, *, dataset_name: str, session_ids: list[str]) -> CogneeImproveResult:
        improve = getattr(self._cognee, "improve")
        kwargs = self._supported_kwargs(
            improve,
            {
                "session_ids": session_ids,
                "run_in_background": False,
                "build_global_context_index": False,
            },
        )
        raw = await self._maybe_await(improve(dataset_name, **kwargs))
        return CogneeImproveResult(status="improved", raw=self._jsonable(raw))

    async def _real_forget(self, *, dataset_name: str, data_id: str) -> CogneeForgetResult:
        forget = getattr(self._cognee, "forget")
        parsed_data_id: UUID | str
        try:
            parsed_data_id = UUID(data_id)
        except ValueError:
            parsed_data_id = data_id
        kwargs = self._supported_kwargs(forget, {"dataset": dataset_name, "data_id": parsed_data_id})
        raw = await self._maybe_await(forget(**kwargs))
        return CogneeForgetResult(status="forgotten", raw=self._jsonable(raw))

    def _fallback_remember(
        self,
        *,
        content: str,
        dataset_name: str,
        session_id: str,
        metadata: dict[str, Any],
        self_improvement: bool,
    ) -> CogneeRememberResult:
        store = self._read_store()
        data_id = str(uuid4())
        store["items"].append(
            {
                "data_id": data_id,
                "dataset_name": dataset_name,
                "session_id": session_id,
                "content": content,
                "metadata": metadata,
                "permanent": bool(self_improvement),
                "forgotten": False,
            }
        )
        self._write_store(store)
        return CogneeRememberResult(data_id=data_id, status="fallback_session_stored", raw={"data_id": data_id})

    def _fallback_recall(
        self,
        *,
        query: str,
        dataset_name: str,
        session_id: str | None,
        top_k: int,
    ) -> CogneeRecallResult:
        store = self._read_store()
        query_tokens = set(self._tokens(query))
        scored: list[CogneeRecallItem] = []
        for item in store["items"]:
            if item["dataset_name"] != dataset_name or item.get("forgotten"):
                continue
            content_tokens = set(self._tokens(item["content"]))
            metadata = item.get("metadata", {})
            meta_tokens = set(self._tokens(" ".join(str(v) for v in metadata.values())))
            overlap = len(query_tokens & (content_tokens | meta_tokens))
            if overlap == 0 and query_tokens:
                continue
            if session_id and item.get("session_id") == session_id:
                overlap += 1
            scored.append(
                CogneeRecallItem(
                    content=item["content"],
                    score=float(overlap),
                    data_id=item["data_id"],
                    metadata={**metadata, "permanent": item.get("permanent", False)},
                    source=metadata.get("source"),
                )
            )
        scored.sort(key=lambda value: value.score, reverse=True)
        selected = scored[:top_k]
        answer = "\n".join(item.content for item in selected) if selected else None
        return CogneeRecallResult(answer=answer, items=selected, raw={"mode": "fallback"}, status="fallback_ok")

    def _fallback_improve(self, *, dataset_name: str, session_ids: list[str]) -> CogneeImproveResult:
        store = self._read_store()
        promoted = 0
        for item in store["items"]:
            if item["dataset_name"] == dataset_name and item.get("session_id") in session_ids and not item.get("forgotten"):
                item["permanent"] = True
                promoted += 1
        self._write_store(store)
        return CogneeImproveResult(status="fallback_improved", raw={"promoted": promoted})

    def _fallback_forget(self, *, dataset_name: str, data_id: str) -> CogneeForgetResult:
        store = self._read_store()
        forgotten = 0
        for item in store["items"]:
            if item["dataset_name"] == dataset_name and item["data_id"] == data_id:
                item["forgotten"] = True
                forgotten += 1
        self._write_store(store)
        if forgotten == 0:
            raise CogneeAdapterError(f"Cognee data_id not found: {data_id}")
        return CogneeForgetResult(status="fallback_forgotten", raw={"forgotten": forgotten})

    def _read_store(self) -> dict[str, Any]:
        path = self.settings.fallback_store
        if not path.exists():
            return {"items": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_store(self, store: dict[str, Any]) -> None:
        path = self.settings.fallback_store
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(store, indent=2), encoding="utf-8")

    def _supported_kwargs(self, fn: Any, candidates: dict[str, Any]) -> dict[str, Any]:
        signature = inspect.signature(fn)
        allows_kwargs = any(param.kind == inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values())
        return {
            key: value
            for key, value in candidates.items()
            if value is not None and (allows_kwargs or key in signature.parameters)
        }

    def _llm_config(self) -> Any:
        if not self.settings.has_real_cognee_config:
            return None
        try:
            from cognee.infrastructure.llm.config import LLMConfig

            return LLMConfig(
                llm_provider=self.settings.llm_provider,
                llm_model=self.settings.llm_model,
                llm_endpoint=self.settings.llm_endpoint or "",
                llm_api_key=self.settings.llm_api_key,
            )
        except Exception:
            return None

    def _embedding_config(self) -> Any:
        if not self.settings.embedding_provider or not self.settings.embedding_model:
            return None
        try:
            from cognee.infrastructure.databases.vector.embeddings.config import EmbeddingConfig

            return EmbeddingConfig(
                embedding_provider=self.settings.embedding_provider,
                embedding_model=self.settings.embedding_model,
                embedding_dimensions=self.settings.embedding_dimensions,
                embedding_endpoint=self.settings.embedding_endpoint,
                embedding_api_key=self.settings.embedding_api_key,
                huggingface_tokenizer=self.settings.huggingface_tokenizer,
            )
        except Exception:
            return None

    def _fallback_reason(self) -> str:
        if self.settings.cognee_mode == "fallback":
            return "COGNEE_MODE=fallback was selected."
        missing = ", ".join(self.settings.real_cognee_missing)
        if missing:
            return f"COGNEE_MODE=auto fell back because real Cognee configuration is missing: {missing}."
        if self._version is None:
            return "COGNEE_MODE=auto fell back because the cognee package is not installed."
        return "COGNEE_MODE=auto fell back."

    async def _maybe_await(self, value: Any) -> Any:
        if inspect.isawaitable(value):
            return await asyncio.wait_for(value, timeout=self.settings.api_timeout_seconds)
        return value

    def _normalize_recall(self, raw: Any) -> list[CogneeRecallItem]:
        if raw is None:
            return []
        if isinstance(raw, str):
            return [CogneeRecallItem(content=raw, score=1.0)]
        if isinstance(raw, dict):
            candidates = raw.get("results") or raw.get("items") or raw.get("context") or []
            if isinstance(candidates, str):
                return [CogneeRecallItem(content=candidates, score=1.0)]
            if isinstance(candidates, list):
                return [self._item_from_any(item) for item in candidates]
            return [self._item_from_any(raw)]
        if isinstance(raw, list):
            return [self._item_from_any(item) for item in raw]
        return [CogneeRecallItem(content=str(raw), score=1.0)]

    def _item_from_any(self, value: Any) -> CogneeRecallItem:
        if isinstance(value, str):
            return CogneeRecallItem(content=value, score=1.0)
        if isinstance(value, dict):
            content = (
                value.get("content")
                or value.get("text")
                or value.get("data")
                or value.get("answer")
                or json.dumps(value, default=str)
            )
            metadata_value = value.get("metadata") if isinstance(value.get("metadata"), dict) else {}
            data_id = value.get("data_id") or value.get("id") or metadata_value.get("data_id")
            score = value.get("score") or value.get("confidence") or 0.0
            return CogneeRecallItem(
                content=str(content),
                score=float(score),
                data_id=str(data_id) if data_id else None,
                metadata=metadata_value,
                source=value.get("source") or metadata_value.get("source"),
            )
        return CogneeRecallItem(content=str(value), score=1.0)

    def _extract_data_id(self, raw: Any) -> str | None:
        if raw is None:
            return None
        if hasattr(raw, "to_dict"):
            try:
                found = self._extract_data_id(raw.to_dict())
                if found:
                    return found
            except Exception:
                pass
        if hasattr(raw, "items") and isinstance(getattr(raw, "items"), list):
            found = self._extract_data_id(getattr(raw, "items"))
            if found:
                return found
        if isinstance(raw, dict):
            for key in ("data_id", "id", "uuid"):
                if raw.get(key):
                    return str(raw[key])
            for value in raw.values():
                found = self._extract_data_id(value)
                if found:
                    return found
        if isinstance(raw, list):
            for value in raw:
                found = self._extract_data_id(value)
                if found:
                    return found
        for attr in ("data_id", "id", "uuid"):
            if hasattr(raw, attr):
                return str(getattr(raw, attr))
        return None

    def _extract_answer(self, raw: Any) -> str | None:
        if isinstance(raw, str):
            return raw
        if isinstance(raw, dict):
            answer = raw.get("answer") or raw.get("response") or raw.get("text")
            if answer:
                return str(answer)
        return None

    def _jsonable(self, raw: Any) -> Any:
        if hasattr(raw, "to_dict"):
            try:
                return raw.to_dict()
            except Exception:
                pass
        try:
            json.dumps(raw, default=str)
            return raw
        except TypeError:
            return str(raw)

    def _tokens(self, value: str) -> list[str]:
        return [token for token in re.findall(r"[a-zA-Z0-9]+", value.lower()) if len(token) > 2]


def get_cognee_adapter() -> CogneeMemoryAdapter:
    return CogneeMemoryAdapter()
