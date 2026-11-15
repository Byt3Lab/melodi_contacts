from __future__ import annotations

from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_contacts"
PREFIX_TABLE = "ml_base_"


class ContactTables(BaseModuleTables):
    CONTACTS = f"{PREFIX_TABLE}contacts"
    CONTACT_ADDRESSES = f"{PREFIX_TABLE}contact_addresses"
    CONTACT_CHANNELS = f"{PREFIX_TABLE}contact_channels"
    CONTACT_CATEGORIES = f"{PREFIX_TABLE}contact_categories"
    CONTACT_CATEGORY_REL = f"{PREFIX_TABLE}contact_category_rel"
    CONTACT_COMPANY_REL = f"{PREFIX_TABLE}contact_company_rel"
    GEO_COUNTRIES = f"{PREFIX_TABLE}geo_countries"
    GEO_REGIONS = f"{PREFIX_TABLE}geo_regions"
    GEO_CITIES = f"{PREFIX_TABLE}geo_cities"
