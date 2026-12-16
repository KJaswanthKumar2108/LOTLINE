import logging
import time
from typing import Any, Dict, List, Optional

from hindsight_client import Hindsight

from app.config import get_settings

logger = logging.getLogger("lotline.hindsight")


class HindsightService:
    """
    Official Hindsight Python SDK wrapper for LOTLINE institutional memory.
    Includes transient-error retries, org-scoped bank isolation, and honest unavailability reporting.
    Never fabricates memories when Hindsight Cloud is unconfigured or unreachable.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Optional[Hindsight] = None
        self._ensured_banks: set[str] = set()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.HINDSIGHT_API_KEY and self.settings.HINDSIGHT_API_URL)

    def bank_id_for_org(self, org_slug: str) -> str:
        clean_slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in org_slug.lower())
        return f"{self.settings.HINDSIGHT_BANK_ID}-{clean_slug}"

    def _new_client(self) -> Optional[Hindsight]:
        if not self.is_configured:
            return None
        return Hindsight(
            base_url=self.settings.HINDSIGHT_API_URL,
            api_key=self.settings.HINDSIGHT_API_KEY,
            timeout=30.0,
        )

    def _run_with_client(self, fn, max_attempts: int = 2):
        last_exc = None
        for attempt in range(1, max_attempts + 1):
            client = self._new_client()
            if client is None:
                return None
            try:
                return fn(client)
            except Exception as exc:
                last_exc = exc
                if attempt < max_attempts:
                    time.sleep(0.4 * attempt)
            finally:
                try:
                    client.close()
                except Exception:
                    pass
        raise last_exc  # type: ignore[misc]

    def ensure_bank(self, bank_id: str, org_name: str) -> Dict[str, Any]:
        if not self.is_configured:
            return {"available": False, "status": "UNAVAILABLE", "error": "HINDSIGHT_API_KEY not configured"}
        if bank_id in self._ensured_banks:
            return {"available": True, "status": "READY", "bank_id": bank_id}
        try:
            self._run_with_client(
                lambda client: client.create_bank(
                    bank_id=bank_id,
                    name=f"LOTLINE Institutional Memory - {org_name}",
                    mission=(
                        "Retain verified food-safety incident investigations, corrective actions, "
                        "and verified effectiveness outcomes to inform future operational decisions."
                    ),
                )
            )
            self._ensured_banks.add(bank_id)
            return {"available": True, "status": "READY", "bank_id": bank_id}
        except Exception as exc:
            logger.warning("Hindsight create_bank failed for %s: %s", bank_id, type(exc).__name__)
            return {"available": False, "status": "FAILED", "error": f"{type(exc).__name__}: {str(exc)[:180]}"}

    def retain_experience(
        self,
        *,
        bank_id: str,
        org_name: str,
        content: str,
        context: str,
        document_id: str,
        metadata: Optional[Dict[str, str]] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "available": False,
                "operation_status": "FAILED",
                "error": "Hindsight service unavailable: HINDSIGHT_API_KEY is not configured.",
            }
        self.ensure_bank(bank_id, org_name)
        try:
            resp = self._run_with_client(
                lambda client: client.retain(
                    bank_id=bank_id,
                    content=content,
                    context=context,
                    document_id=document_id,
                    metadata=metadata or {},
                    tags=tags or [],
                )
            )
            return {
                "available": True,
                "operation_status": "RETAIN_COMPLETED",
                "bank_id": bank_id,
                "document_id": document_id,
                "response": resp.model_dump() if hasattr(resp, "model_dump") else str(resp),
            }
        except Exception as exc:
            logger.error("Hindsight retain failed: %s", type(exc).__name__)
            return {
                "available": False,
                "operation_status": "FAILED",
                "bank_id": bank_id,
                "error": f"Hindsight retain failed ({type(exc).__name__}): {str(exc)[:200]}",
            }

    def recall_memories(
        self,
        *,
        bank_id: str,
        query: str,
        tags: Optional[List[str]] = None,
        max_tokens: int = 2048,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "available": False,
                "operation_status": "UNAVAILABLE",
                "results": [],
                "error": "Hindsight service unavailable: HINDSIGHT_API_KEY is not configured.",
            }
        try:
            resp = self._run_with_client(
                lambda client: client.recall(
                    bank_id=bank_id,
                    query=query,
                    budget="mid",
                    max_tokens=max_tokens,
                    tags=tags,
                    tags_match="any",
                )
            )
            items = []
            for r in getattr(resp, "results", []) or []:
                items.append({
                    "id": getattr(r, "id", None),
                    "type": getattr(r, "type", "experience"),
                    "text": getattr(r, "text", ""),
                    "context": getattr(r, "context", None),
                    "metadata": getattr(r, "metadata", None) or {},
                    "tags": getattr(r, "tags", None) or [],
                    "document_id": getattr(r, "document_id", None),
                })
            return {
                "available": True,
                "operation_status": "RECALL_COMPLETED",
                "bank_id": bank_id,
                "results": items,
            }
        except Exception as exc:
            logger.error("Hindsight recall failed: %s", type(exc).__name__)
            return {
                "available": False,
                "operation_status": "FAILED",
                "bank_id": bank_id,
                "results": [],
                "error": f"Hindsight recall failed ({type(exc).__name__}): {str(exc)[:200]}",
            }

    def reflect_on_experience(
        self,
        *,
        bank_id: str,
        query: str,
        context: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "available": False,
                "operation_status": "UNAVAILABLE",
                "text": "",
                "error": "Hindsight service unavailable: HINDSIGHT_API_KEY is not configured.",
            }
        try:
            resp = self._run_with_client(
                lambda client: client.reflect(
                    bank_id=bank_id,
                    query=query,
                    budget="low",
                    context=context,
                    tags=tags,
                    tags_match="any",
                )
            )
            return {
                "available": True,
                "operation_status": "REFLECT_COMPLETED",
                "bank_id": bank_id,
                "text": getattr(resp, "text", "") or "",
            }
        except Exception as exc:
            logger.error("Hindsight reflect failed: %s", type(exc).__name__)
            return {
                "available": False,
                "operation_status": "FAILED",
                "bank_id": bank_id,
                "text": "",
                "error": f"Hindsight reflect failed ({type(exc).__name__}): {str(exc)[:200]}",
            }

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None


hindsight_service = HindsightService()
