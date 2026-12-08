import json
import os
import unittest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.module.module_manager import ModuleManager
from modules.melodi_contacts.config import ContactTables, MODULE_NAME, PREFIX_TABLE
from modules.melodi_contacts.models import ContactAddressModel, ContactChannelModel, ContactModel
from modules.melodi_contacts.module import ContactsModule
from modules.melodi_contacts.services import ContactService, ContactValidationError, ContactVetoError


class _InMemoryDB:
    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def create_tables(self) -> None:
        tables = [ContactModel.__table__, ContactAddressModel.__table__, ContactChannelModel.__table__]
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda sc: ContactModel.metadata.create_all(sc, tables=tables))

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiContactsModule(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = _InMemoryDB()
        await self.db.create_tables()
        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = ContactsModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.t = lambda key, default=None, context=None: default or key

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        self.service = ContactService(self.mod)
        self.mod.contact_service = self.service

    async def asyncTearDown(self):
        await self.db.close()

    def test_01_standalone_manifest_prefix_and_no_inter_module_fks(self):
        mm = ModuleManager.__new__(ModuleManager)
        self.assertTrue(mm.is_valid_module_name("melodi_contacts"))
        self.assertIn("melodi_contacts", PREFIX_TABLE)
        self.assertTrue(ContactTables.CONTACTS.startswith(PREFIX_TABLE))

        with open("modules/melodi_contacts/infos.json", encoding="utf-8") as fh:
            info = json.load(fh)
        self.assertEqual(info["depends"], ["base"])

        own_tables = {ContactTables.CONTACTS, ContactTables.ADDRESSES, ContactTables.CHANNELS}
        for model in (ContactModel, ContactAddressModel, ContactChannelModel):
            for fk in model.__table__.foreign_keys:
                self.assertIn(fk.column.table.name, own_tables)

    async def test_02_module_load_rbac_nav_and_optional_integrations(self):
        mod = ContactsModule()
        mod.app = self.app
        mod.api_router = MagicMock()
        mod.api_admin_router = MagicMock()
        mod.admin_router = MagicMock()
        mod.add_action = MagicMock()
        mod.register_navigation = MagicMock()
        mod.integration_with_module = AsyncMock()

        await mod.load()

        self.assertEqual(mod.integration_with_module.await_count, 2)
        nav_kwargs = mod.register_navigation.call_args.kwargs
        self.assertEqual(nav_kwargs["required_permission"], "melodi_contacts.contacts:read")
        for child in nav_kwargs["children"]:
            self.assertEqual(child["required_permission"], "melodi_contacts.contacts:read")

        for lang in ("fr", "en"):
            self.assertTrue(os.path.exists(f"modules/melodi_contacts/langs/{lang}/messages.json"))

    async def test_03_crud_find_or_create_and_source_traceability(self):
        # Création d'un adhérent depuis byt3lab_asso
        member = await self.service.find_or_create(
            {
                "contact_type": "person",
                "first_name": "Amina",
                "last_name": "Ndiaye",
                "email": "amina@asso.org",
                "is_member": True,
                "source_module": "byt3lab_asso",
                "source_entity_type": "member",
                "source_entity_id": "mem_007",
                "source_reference": "ADH-2026-007",
                "source_url": "/admin/byt3lab_asso/#/members/mem_007",
            }
        )
        self.assertEqual(member["display_name"], "Amina Ndiaye")
        self.assertEqual(member["source_module"], "byt3lab_asso")

        # Deuxième appel idempotent -> renvoie le même contact
        same = await self.service.find_or_create(
            {
                "first_name": "Amina",
                "last_name": "Ndiaye",
                "source_module": "byt3lab_asso",
                "source_entity_type": "member",
                "source_entity_id": "mem_007",
            }
        )
        self.assertEqual(same["id"], member["id"])

        # Filtrage par source_module
        by_asso = await self.service.list_contacts(source_module="byt3lab_asso")
        self.assertEqual(by_asso["total"], 1)

        with self.assertRaises(ContactValidationError):
            await self.service.save_contact({"contact_type": "person"})

    async def test_04_before_delete_virtual_fk_veto(self):
        c = await self.service.save_contact({"contact_type": "company", "company_name": "SARL Alpha"})

        async def veto_contact(payload):
            if payload["entity_id"] == c["id"]:
                payload["allowed"] = False
                payload["reason"] = "Contact référencé par melodi_invoicing"
            return payload

        self.filters["contact.before_delete"] = [veto_contact]
        with self.assertRaises(ContactVetoError):
            await self.service.delete_contact(c["id"])

        self.filters.clear()
        deleted = await self.service.delete_contact(c["id"])
        self.assertTrue(deleted["deleted"])


if __name__ == "__main__":
    unittest.main()
