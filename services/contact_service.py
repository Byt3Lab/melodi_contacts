from __future__ import annotations

import json
import uuid
from typing import Any

from modules.melodi_contacts.config import ContactConfig
from modules.melodi_contacts.repositories.contact_repository import ContactRepository


class ContactError(Exception):
    status_code = 400
    code = "CONTACT_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class ContactValidationError(ContactError):
    status_code = 400
    code = "VALIDATION_FAILED"


class ContactNotFoundError(ContactError):
    status_code = 404
    code = "NOT_FOUND"


class ContactVetoError(ContactError):
    status_code = 409
    code = "DELETE_RESTRICTED"


class ContactService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = ContactRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(self, hook_name: str, entity: Any, entity_id: Any, session: Any) -> None:
        payload = {
            "entity": entity,
            "entity_id": entity_id,
            "session": session,
            "allowed": True,
            "reason": None,
        }
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise ContactVetoError(
                result.get("reason")
                or "Suppression refusée : ce contact est référencé par un autre module."
            )

    async def get_stats(self) -> dict[str, int]:
        return await self.repo.get_stats()

    async def list_contacts(self, **kwargs: Any) -> dict[str, Any]:
        items, total = await self.repo.list_contacts(**kwargs)
        return {"items": [c.to_dict() for c in items], "total": total}

    async def get_contact(self, contact_id: str) -> dict[str, Any]:
        cid = str(contact_id or "").strip()
        if not cid:
            raise ContactValidationError("contact_id requis.")
        obj = await self.repo.get_contact(cid)
        if not obj:
            raise ContactNotFoundError(f"Contact introuvable : {cid}")
        return obj.to_dict(include_relations=True)

    async def save_contact(self, payload: dict[str, Any], *, contact_id_override: str | None = None) -> dict[str, Any]:
        contact_type = str(payload.get("contact_type") or "person").strip().lower()
        if contact_type not in ContactConfig.VALID_TYPES:
            raise ContactValidationError("contact_type doit être 'person' ou 'company'.")

        first_name = str(payload.get("first_name") or "").strip() or None
        last_name = str(payload.get("last_name") or "").strip() or None
        company_name = str(payload.get("company_name") or "").strip() or None
        display_name = str(payload.get("display_name") or "").strip()

        if not display_name:
            if contact_type == "company":
                display_name = company_name or ""
            else:
                display_name = " ".join(p for p in (first_name, last_name) if p).strip() or (company_name or "")

        if not display_name:
            raise ContactValidationError(
                "display_name (ou first_name/last_name/company_name) est requis.",
                details={"display_name": ["Champ requis"]},
            )

        tags_raw = payload.get("tags") or []
        if isinstance(tags_raw, str):
            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
        elif isinstance(tags_raw, list):
            tags = [str(t).strip() for t in tags_raw if str(t).strip()]
        else:
            tags = []

        metadata = payload.get("metadata")
        metadata_json = json.dumps(metadata, ensure_ascii=False) if isinstance(metadata, (dict, list)) else None

        data = {
            "code": str(payload.get("code") or "").strip().upper() or None,
            "contact_type": contact_type,
            "display_name": display_name,
            "first_name": first_name,
            "last_name": last_name,
            "company_name": company_name,
            "job_title": str(payload.get("job_title") or "").strip() or None,
            "tax_id": str(payload.get("tax_id") or "").strip() or None,
            "email": str(payload.get("email") or "").strip().lower() or None,
            "phone": str(payload.get("phone") or "").strip() or None,
            "mobile": str(payload.get("mobile") or "").strip() or None,
            "website": str(payload.get("website") or "").strip() or None,
            "notes": str(payload.get("notes") or "").strip() or None,
            "is_customer": bool(payload.get("is_customer", False)),
            "is_supplier": bool(payload.get("is_supplier", False)),
            "is_member": bool(payload.get("is_member", False)),
            "is_partner": bool(payload.get("is_partner", False)),
            "tags_json": json.dumps(list(dict.fromkeys(tags)), ensure_ascii=False),
            "parent_contact_id": str(payload.get("parent_contact_id") or "").strip() or None,
            "country_code": str(payload.get("country_code") or "").strip().upper() or None,
            "region_id": str(payload.get("region_id") or "").strip() or None,
            "city_id": str(payload.get("city_id") or "").strip() or None,
            "branch_id": str(payload.get("branch_id") or "").strip() or None,
            "avatar_media_id": str(payload.get("avatar_media_id") or "").strip() or None,
            "source_module": str(payload.get("source_module") or ContactConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_entity_type": str(payload.get("source_entity_type") or "").strip() or None,
            "source_entity_id": str(payload.get("source_entity_id") or "").strip() or None,
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
            "source_url": str(payload.get("source_url") or "").strip() or None,
            "metadata_json": metadata_json,
            "is_active": bool(payload.get("is_active", True)),
        }

        target_id = str(contact_id_override or payload.get("id") or "").strip()
        if target_id:
            existing = await self.repo.get_contact(target_id)
            if existing:
                updated = await self.repo.update_contact(target_id, data)
                result = updated.to_dict(include_relations=True)
                await self._emit_event("contact.updated", result)
                return result

        new_id = target_id or f"ct_{uuid.uuid4().hex[:12]}"
        created = await self.repo.create_contact({"id": new_id, **data})
        result = created.to_dict(include_relations=True)
        await self._emit_event("contact.created", result)
        return result

    async def find_or_create(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Utilitaire idempotent pour les modules métiers (ex: byt3lab_asso créant un adhérent)."""
        existing = await self.repo.find_by_email_or_source(
            email=payload.get("email"),
            source_module=payload.get("source_module"),
            source_entity_type=payload.get("source_entity_type"),
            source_entity_id=payload.get("source_entity_id"),
        )
        if existing:
            return existing.to_dict(include_relations=True)
        return await self.save_contact(payload)

    async def delete_contact(self, contact_id: str) -> dict[str, Any]:
        cid = str(contact_id or "").strip()
        if not cid:
            raise ContactValidationError("contact_id requis.")
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_contact(cid, session=session)
                if not entity:
                    raise ContactNotFoundError(f"Contact introuvable : {cid}")
                await self._run_before_delete("contact.before_delete", entity, cid, session)
                await self.repo.delete_contact(cid, session=session)
        await self._emit_event("contact.deleted", {"id": cid})
        return {"id": cid, "deleted": True}

    async def resolve_batch(self, contact_ids: list[str]) -> dict[str, dict[str, Any]]:
        if not contact_ids:
            return {}
        rows, _ = await self.repo.list_contacts(ids=contact_ids, limit=len(contact_ids) + 10)
        return {c.id: c.to_dict() for c in rows}
