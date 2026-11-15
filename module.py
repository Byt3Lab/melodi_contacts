from __future__ import annotations

from typing import Any
from core.module import ApplicationModule
from modules.melodi_contacts.controllers.api import ContactsAPIController
from modules.melodi_contacts.controllers.web import ContactsWebController
from modules.melodi_contacts.repositories.contact_repository import ContactRepository


class ContactsModule(ApplicationModule):
    def __init__(self):
        super().__init__(name="melodi_contacts", router_name="melodi_contacts")
        self.contact_repo: ContactRepository | None = None

    async def load(self):
        self.contact_repo = ContactRepository(self)

        # 1. Routes API
        self.api_router.add_route("/contacts", ContactsAPIController.get_contacts, methods=["GET"])
        self.api_router.add_route("/contacts/<contact_id>", ContactsAPIController.get_contact, methods=["GET"])

        self.api_admin_router.add_route("/contacts", ContactsAPIController.get_contacts, methods=["GET"])
        self.api_admin_router.add_route("/contacts", ContactsAPIController.create_contact, methods=["POST"])
        self.api_admin_router.add_route("/contacts/<contact_id>", ContactsAPIController.get_contact, methods=["GET"])
        self.api_admin_router.add_route("/contacts/<contact_id>", ContactsAPIController.update_contact, methods=["PUT"])
        self.api_admin_router.add_route("/contacts/<contact_id>", ContactsAPIController.delete_contact, methods=["DELETE"])
        self.api_admin_router.add_route("/categories", ContactsAPIController.get_categories, methods=["GET"])

        # 2. Routes Web
        self.admin_router.add_route("/", ContactsWebController.index, methods=["GET"])

        # 3. Actions Hooks
        self.add_action("list_contacts", self.action_list_contacts)
        self.add_action("get_contact", self.action_get_contact)
        self.add_action("create_contact", self.action_create_contact)
        self.add_action("update_contact", self.action_update_contact)

        # 4. Navigation
        self.add_navigation()

    def add_navigation(self):
        self.app.registry.add_nav_item(
            {
                "id": "nav_melodi_contacts",
                "label": "Contacts",
                "icon": "name=contacts&fill=white",
                "url": "/admin/melodi_contacts/",
                "priority": 65,
                "module_name": self.name
            },
            zone="admin_sidebar"
        )

    async def action_list_contacts(self, payload: dict | None = None) -> list[dict[str, Any]]:
        contacts = await self.contact_repo.get_all_contacts()
        return [
            {
                "contact_id": c.contact_id,
                "name": c.company_name if not c.is_person else f"{c.first_name or ''} {c.last_name or ''}".strip(),
                "email": c.email,
                "phone": c.phone,
                "is_person": c.is_person
            }
            for c in contacts
        ]

    async def action_get_contact(self, payload: dict) -> dict[str, Any] | None:
        contact_id = payload.get("contact_id")
        c = await self.contact_repo.get_contact_by_id(contact_id)
        if not c:
            return None
        return {
            "contact_id": c.contact_id,
            "name": c.company_name if not c.is_person else f"{c.first_name or ''} {c.last_name or ''}".strip(),
            "first_name": c.first_name,
            "last_name": c.last_name,
            "company_name": c.company_name,
            "email": c.email,
            "phone": c.phone,
            "is_person": c.is_person
        }

    async def action_create_contact(self, payload: dict) -> dict[str, Any]:
        c = await self.contact_repo.create_contact(payload)
        return {"contact_id": c.contact_id}

    async def action_update_contact(self, payload: dict) -> dict[str, Any]:
        contact_id = payload.get("contact_id")
        c = await self.contact_repo.update_contact(contact_id, payload)
        return {"success": bool(c)}


module = ContactsModule()
