from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_contacts"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class ContactTables(BaseModuleTables):
    """Tables SQL dynamiquement préfixées pour melodi_contacts."""

    CONTACTS = f"{PREFIX_TABLE}contacts"
    ADDRESSES = f"{PREFIX_TABLE}addresses"
    CHANNELS = f"{PREFIX_TABLE}channels"


class ContactConfig:
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    DEFAULT_SOURCE_MODULE = "melodi_contacts"
    VALID_TYPES = ("person", "company")
    VALID_CHANNEL_TYPES = ("email", "phone", "mobile", "whatsapp", "linkedin", "website", "other")
