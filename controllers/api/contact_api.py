from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_contacts.config import ContactConfig
from modules.melodi_contacts.services import ContactError, ContactService


class ContactAPIController:
    """Contrôleur API REST JSON autonome pour `melodi_contacts`."""

    @staticmethod
    def _get_service(request: Request) -> ContactService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_contacts")
        if module and getattr(module, "contact_service", None):
            return module.contact_service
        return ContactService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(q: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(q.get("limit", ContactConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = ContactConfig.DEFAULT_LIMIT
        try:
            offset = int(q.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _parse_opt_bool(val: Any) -> bool | None:
        if val is None or val == "":
            return None
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, ContactError):
            return response.render_json(
                {"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
                status_code=exc.status_code,
            )
        return response.render_json(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
            status_code=500,
        )

    @staticmethod
    @require_permission("melodi_contacts.contacts:read")
    async def stats(request: Request, response: Response):
        try:
            data = await ContactAPIController._get_service(request).get_stats()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_contacts.contacts:read")
    async def list_contacts(request: Request, response: Response):
        try:
            q = ContactAPIController._query(request)
            limit, offset = ContactAPIController._parse_pagination(q)
            res = await ContactAPIController._get_service(request).list_contacts(
                search=q.get("search") or q.get("q") or None,
                contact_type=q.get("contact_type") or None,
                is_customer=ContactAPIController._parse_opt_bool(q.get("is_customer")),
                is_supplier=ContactAPIController._parse_opt_bool(q.get("is_supplier")),
                is_member=ContactAPIController._parse_opt_bool(q.get("is_member")),
                is_partner=ContactAPIController._parse_opt_bool(q.get("is_partner")),
                source_module=q.get("source_module") or None,
                branch_id=q.get("branch_id") or None,
                active_only=bool(ContactAPIController._parse_opt_bool(q.get("active_only"))),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_contacts.contacts:read")
    async def get_contact(request: Request, response: Response):
        try:
            cid = request.params.get("contact_id") or ContactAPIController._query(request).get("contact_id")
            data = await ContactAPIController._get_service(request).get_contact(str(cid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_contacts.contacts:write")
    async def save_contact(request: Request, response: Response):
        try:
            body = await ContactAPIController._read_json(request)
            override = request.params.get("contact_id")
            data = await ContactAPIController._get_service(request).save_contact(body, contact_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_contacts.contacts:write")
    async def delete_contact(request: Request, response: Response):
        try:
            q = ContactAPIController._query(request)
            cid = request.params.get("contact_id") or q.get("contact_id") or q.get("id")
            data = await ContactAPIController._get_service(request).delete_contact(str(cid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_contacts.contacts:read")
    async def resolve_batch(request: Request, response: Response):
        try:
            body = await ContactAPIController._read_json(request)
            data = await ContactAPIController._get_service(request).resolve_batch(body.get("contact_ids") or [])
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return ContactAPIController._error_response(response, exc)
