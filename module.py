from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Permission
from core.utils.url import _url
from modules.melodi_contacts.components import contact_filter_comp
from modules.melodi_contacts.config import ContactTables
from modules.melodi_contacts.controllers.api import ContactAPIController
from modules.melodi_contacts.controllers.web import ContactWebController
from modules.melodi_contacts.services import ContactService


class ContactsModule(ApplicationModule):
    """Module de base autonome de répertoire universel des contacts & tiers."""

    def __init__(self) -> None:
        super().__init__(name="melodi_contacts", router_name="melodi_contacts")
        self.contact_service: ContactService | None = None

    def _get_permissions(self) -> list[Permission]:
        return [
            Permission(self, "contacts:read", description="Consulter l'annuaire des contacts et tiers"),
            Permission(self, "contacts:write", description="Créer, modifier et supprimer les contacts et tiers"),
        ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_contacts.models import ContactAddressModel, ContactChannelModel, ContactModel

        await self.app.db.create_all([ContactModel, ContactAddressModel, ContactChannelModel])

    def _register_actions(self) -> None:
        self.add_action("contacts.list", self.action_list_contacts)
        self.add_action("contacts.get", self.action_get_contact)
        self.add_action("contacts.save", self.action_save_contact)
        self.add_action("contacts.find_or_create", self.action_find_or_create)
        self.add_action("contacts.delete", self.action_delete_contact)
        self.add_action("contacts.resolve", self.action_resolve)

    def _register_routes(self) -> None:
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", ContactAPIController.stats, methods=["GET"])
            router.add_route("/contacts", ContactAPIController.list_contacts, methods=["GET"])
            router.add_route("/contacts", ContactAPIController.save_contact, methods=["POST"])
            router.add_route("/contacts/<contact_id>", ContactAPIController.get_contact, methods=["GET"])
            router.add_route("/contacts/<contact_id>", ContactAPIController.save_contact, methods=["PUT"])
            router.add_route("/contacts/<contact_id>", ContactAPIController.delete_contact, methods=["DELETE"])
            router.add_route("/resolve", ContactAPIController.resolve_batch, methods=["POST"])

        self.admin_router.add_route("", ContactWebController.index, methods=["GET"])
        self.admin_router.add_route("/", ContactWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_contacts.contacts:read"
        self.register_navigation(
            id="melodi_contacts_root",
            label="Contacts",
            icon="name=contacts&fill=white",
            url="/admin/melodi_contacts/#/all",
            priority=38,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_contacts_all",
                    "label": "Tous les contacts",
                    "icon": "name=groups&fill=white",
                    "url": "/admin/melodi_contacts/#/all",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_contacts_persons",
                    "label": "Particuliers",
                    "icon": "name=person&fill=white",
                    "url": "/admin/melodi_contacts/#/persons",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_contacts_companies",
                    "label": "Entreprises & Organisations",
                    "icon": "name=domain&fill=white",
                    "url": "/admin/melodi_contacts/#/companies",
                    "required_permission": perm_read,
                },
            ],
        )

    async def _integrate_with_geo(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_geo",
            hook_name="country.before_delete",
            source_table=ContactTables.CONTACTS,
            source_column="country_code",
            target_table="ml_melodi_geo_countries",
            target_column="code_iso",
            on_delete="SET_NULL",
            description="Détache country_code d'un contact si le pays est supprimé.",
        )

    async def _integrate_with_branches(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_branches",
            hook_name="branch.before_delete",
            source_table=ContactTables.CONTACTS,
            source_column="branch_id",
            target_table="ml_melodi_branches_branches",
            target_column="id",
            on_delete="SET_NULL",
            description="Détache branch_id d'un contact si l'agence est supprimée.",
        )

    def _register_components(self) -> None:
        if getattr(self, "app", None) and getattr(self.app, "component_registry", None):
            self.register_many_components({
                "contact_filter": contact_filter_comp,
                "contact_filter_comp": contact_filter_comp,
            })

    def _register_assets(self) -> None:
        def _resolve_url(context: dict[str, Any]) -> str:
            opts: dict[str, Any] = {"module": "melodi_contacts", "path": ["components", "index.js"]}
            if context.get("app_version"):
                opts["v"] = context["app_version"]
            return _url("static", opts)

        self.enqueue_script(
            "melodi-contacts-components",
            _resolve_url,
            scope="all",
            priority=20,
            deps=("base-components-index",),
            location="body",
            type="module",
        )

    async def load(self) -> None:
        self.permissions = self._get_permissions()
        self.contact_service = ContactService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()
        self._register_components()
        self._register_assets()

        # Intégrations 100 % optionnelles (le module fonctionne seul sans geo ni branches)
        await self.integration_with_module("melodi_geo", self._integrate_with_geo)
        await self.integration_with_module("melodi_branches", self._integrate_with_branches)

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_contacts(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.contact_service is not None
        return await self.contact_service.list_contacts(
            search=p.get("search"),
            contact_type=p.get("contact_type"),
            is_customer=p.get("is_customer"),
            is_supplier=p.get("is_supplier"),
            is_member=p.get("is_member"),
            is_partner=p.get("is_partner"),
            source_module=p.get("source_module"),
            branch_id=p.get("branch_id"),
            active_only=bool(p.get("active_only", False)),
            ids=p.get("ids"),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_contact(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.contact_service is not None
        cid = p.get("contact_id") or p.get("id")
        if not cid:
            return None
        try:
            return await self.contact_service.get_contact(str(cid))
        except Exception:
            return None

    async def action_save_contact(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.contact_service is not None
        return await self.contact_service.save_contact(payload or {})

    async def action_find_or_create(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.contact_service is not None
        return await self.contact_service.find_or_create(payload or {})

    async def action_delete_contact(self, payload: dict[str, Any]) -> dict[str, Any]:
        p = payload or {}
        assert self.contact_service is not None
        return await self.contact_service.delete_contact(str(p.get("contact_id") or p.get("id") or ""))

    async def action_resolve(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.contact_service is not None
        return await self.contact_service.resolve_batch(p.get("contact_ids") or [])


module = ContactsModule()
