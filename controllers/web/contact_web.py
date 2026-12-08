from __future__ import annotations

from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission
from base.components import admin_layout


class ContactWebController:
    """Contrôleur Web SPA pour MELODI Contacts (/admin/melodi_contacts/). Zéro requête DB."""

    @staticmethod
    @require_permission("melodi_contacts.contacts:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_contacts", name="contacts_shell")
        content.add_template("spa/contacts_shell.html")
        page = Page("MELODI Contacts", admin_layout(content))
        return await response.render_page(page)
