"""Composants UI réutilisables (PageBuilder) du module ``melodi_contacts``.

Responsabilité unique :
    Fournir le composant filtre de contacts (``contact_filter_comp`` /
    ``render_contact_filter``) géré directement par ``melodi_contacts``.
"""

from __future__ import annotations

from typing import Any

from core.page_builder import Component

MODULE_NAME = "melodi_contacts"


def contact_filter_comp(context: dict[str, Any] | None = None) -> Component:
    """Instancie le composant PageBuilder ``contact_filter``."""
    comp = Component(module_name=MODULE_NAME, name="contact_filter", context=context)
    comp.add_template("components/filters/contact_filter.html")
    return comp


def render_contact_filter(
    selected_contact: str | None = None,
    selected_contacts: list[str] | None = None,
    allow_all: bool = True,
    is_multi: bool = False,
    max_selection: int = 0,
    param_name: str = "contact_id",
    label: str = "Contacts",
    show_label: bool = True,
    style_type: str = "modal",
    mode: str = "submit",
    api_url: str = "/api/melodi_contacts/contacts",
    filter_id: str | None = None,
    css_class: str = "",
) -> Component:
    """Helper pour instancier le composant filtre contact autonome API-First."""
    return contact_filter_comp({
        "selected_contact": selected_contact,
        "selected_contacts": selected_contacts or [],
        "allow_all": allow_all,
        "is_multi": is_multi,
        "max_selection": max_selection,
        "param_name": param_name,
        "label": label,
        "show_label": show_label,
        "style_type": style_type,
        "mode": mode,
        "api_url": api_url,
        "filter_id": filter_id,
        "css_class": css_class,
    })


__all__ = ["contact_filter_comp", "render_contact_filter"]
